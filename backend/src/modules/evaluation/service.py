"""Business service for Scoring Config, System Config, Auto Evaluation & Blind Rating."""

import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from common.config import (
    CONFIGS_DIR,
    DEFAULT_WEIGHTS,
    REPO_ROOT,
    load_scoring,
    load_settings,
    load_tools,
    write_scoring_weights_yaml,
    write_system_config_yaml,
)
from common.database import DatabaseSessionManager
from common.exceptions import DomainValidationError, ResourceNotFoundError
from common.schemas import sanitize_for_json, to_asset_url
from engines.evaluator import (
    EvaluationReport,
    calculate_sample_consensus,
    calculate_weighted_score,
    compute_agreement_from_records,
    evaluate_run_directory,
)
from modules.evaluation.repository import EvaluationRepository
from modules.evaluation.schemas import SubmitRatingRequest, SystemConfigPayload, WeightsPayload
from modules.prompt.service import load_task


def assign_blind_codes(run_records: Sequence[Any], seed: int = 42) -> List[Any]:
    """Gán mã ẩn danh ngẫu nhiên (shuffled với seed cố định) theo định dạng 'Sample #001'."""
    records = list(run_records)
    total = len(records)
    if total == 0:
        return records

    width = max(3, len(str(total)))
    codes = [f"Sample #{idx:0{width}d}" for idx in range(1, total + 1)]
    rng = random.Random(seed)
    rng.shuffle(codes)

    for rec, code in zip(records, codes):
        if isinstance(rec, dict):
            rec["blind_code"] = code
        else:
            setattr(rec, "blind_code", code)
    return records


class EvaluationService:
    """Điều phối cấu hình trọng số, đánh giá tự động và chấm điểm mù định tính."""

    def __init__(
        self,
        db_manager: DatabaseSessionManager,
        base_dir: Optional[Path] = None,
        config_dir: Optional[Path] = None,
    ):
        self.db_manager = db_manager
        self.repo = EvaluationRepository(db_manager)
        self.base_dir = Path(base_dir) if base_dir else REPO_ROOT
        self.config_dir = Path(config_dir) if config_dir else CONFIGS_DIR

    def get_weights_and_runs_snapshot(self) -> Dict[str, Any]:
        scoring_cfg = load_scoring(config_dir=self.config_dir)
        run_snapshots = self.repo.list_runs_metric_snapshots()
        return sanitize_for_json(
            {
                "weights": scoring_cfg.weights.model_dump(),
                "runs": run_snapshots,
            }
        )

    def update_weights(self, payload: WeightsPayload) -> Dict[str, Any]:
        try:
            saved_weights = write_scoring_weights_yaml(
                payload.model_dump(),
                config_dir=self.config_dir,
            )
        except Exception as exc:
            raise DomainValidationError(str(exc)) from exc

        updated_runs = self.repo.recalculate_all_scores(
            weights=saved_weights,
            base_outputs_dir=self.base_dir / "outputs",
        )
        return sanitize_for_json(
            {
                "status": "SAVED",
                "weights": saved_weights,
                "recalculated_runs": updated_runs,
            }
        )

    def reset_weights(self) -> Dict[str, Any]:
        saved_weights = write_scoring_weights_yaml(
            dict(DEFAULT_WEIGHTS),
            config_dir=self.config_dir,
        )
        updated_runs = self.repo.recalculate_all_scores(
            weights=saved_weights,
            base_outputs_dir=self.base_dir / "outputs",
        )
        return sanitize_for_json(
            {
                "status": "RESET",
                "weights": saved_weights,
                "recalculated_runs": updated_runs,
            }
        )

    def simulate_weights(self, payload: WeightsPayload) -> Dict[str, Any]:
        weights_dict = payload.model_dump()
        snapshots = self.repo.list_runs_metric_snapshots()
        simulations = []
        for snap in snapshots:
            old_total = float(snap.get("current_total", 0.0) or 0.0)
            raw_scores = snap.get("raw_scores", {})
            new_total = calculate_weighted_score(raw_scores, weights=weights_dict)["weighted_total_score"]
            simulations.append(
                {
                    "run_id": snap["run_id"],
                    "ide_name": snap["ide_name"],
                    "task_id": snap["task_id"],
                    "current_total": round(old_total, 2),
                    "simulated_total": round(new_total, 2),
                    "diff": round(new_total - old_total, 2),
                }
            )
        return sanitize_for_json({"weights": weights_dict, "simulations": simulations})

    def recalculate_scores(self, base_outputs_dir: Optional[Path] = None) -> int:
        scoring_cfg = load_scoring(config_dir=self.config_dir)
        return self.repo.recalculate_all_scores(
            weights=scoring_cfg.weights.model_dump(),
            base_outputs_dir=base_outputs_dir or (self.base_dir / "outputs"),
        )

    def get_system_config(self) -> Dict[str, Any]:
        settings_cfg = load_settings(config_dir=self.config_dir)
        tools_cfg = load_tools(config_dir=self.config_dir)

        execs = settings_cfg.executables.model_dump()
        exec_exists = {k: (Path(v).exists() if v else False) for k, v in execs.items()}

        return sanitize_for_json(
            {
                "settings": {
                    "executables": execs,
                    "executable_exists": exec_exists,
                    "timing": settings_cfg.timing.model_dump(),
                    "viewports": settings_cfg.viewports,
                },
                "tools": {k: v.model_dump() for k, v in tools_cfg.tools.items()},
            }
        )

    def update_system_config(self, payload: SystemConfigPayload) -> Dict[str, Any]:
        try:
            tools_updates = {k: v.model_dump() for k, v in payload.tools.items()}
            write_system_config_yaml(
                executables=payload.executables,
                timing=payload.timing,
                tools_updates=tools_updates,
                config_dir=self.config_dir,
            )
            return self.get_system_config()
        except Exception as exc:
            raise DomainValidationError(str(exc)) from exc

    def evaluate_run_and_sync(self, run_id: str, auto_render: bool = True) -> EvaluationReport:
        outputs_dir = self.base_dir / "outputs"
        task_id: Optional[str] = None
        task_meta = None
        meta_path = outputs_dir / run_id / "run_metadata.json"
        if meta_path.exists():
            import json

            run_meta = json.loads(meta_path.read_text(encoding="utf-8"))
            task_id = run_meta.get("task_id")
            if task_id:
                try:
                    task_meta = load_task(task_id, base_dir=self.base_dir).meta
                except Exception:
                    task_meta = None

        report = evaluate_run_directory(
            run_id=run_id,
            task_id=task_id,
            task_meta=task_meta,
            base_outputs_dir=outputs_dir,
            designs_dir=self.base_dir / "designs",
            scoring_config_path=self.config_dir / "scoring.yaml",
            auto_render=auto_render,
        )

        from modules.run.service import RunService

        self.db_manager.create_all_tables()
        RunService(self.db_manager, base_dir=self.base_dir).sync_run_from_disk(
            run_id=run_id,
            base_outputs_dir=outputs_dir,
        )
        return report

    def list_blind_samples(self) -> List[Dict[str, Any]]:
        """Tuyệt đối không để lộ run_id/ide_name/condition ra API response."""
        return self.repo.list_blind_samples()

    def get_blind_sample_detail(self, blind_code: str) -> Dict[str, Any]:
        detail = self.repo.get_blind_sample_by_code(blind_code)
        if detail is None:
            raise ResourceNotFoundError(f"Không tìm thấy mẫu ẩn danh '{blind_code}'.")

        enriched_shots = []
        for sc in detail["screenshots"]:
            img_rel = sc["image_path"]
            abs_img = (self.base_dir / img_rel) if not Path(img_rel).is_absolute() else Path(img_rel)
            enriched_shots.append(
                {
                    "viewport_width": sc["viewport_width"],
                    "image_url": to_asset_url(img_rel, base_dir=self.base_dir),
                    "exists": abs_img.exists(),
                }
            )

        ref_url = None
        try:
            task_data = load_task(detail["task_id"], base_dir=self.base_dir)
            if task_data.reference_image_path.exists():
                ref_url = to_asset_url(task_data.meta.reference_image, base_dir=self.base_dir)
        except Exception:
            pass

        return sanitize_for_json(
            {
                "blind_code": blind_code,
                "task_id": detail["task_id"],
                "reference_image_url": ref_url,
                "screenshots": enriched_shots,
                "human_ratings": detail["human_ratings"],
            }
        )

    def submit_blind_rating(self, payload: SubmitRatingRequest) -> Dict[str, Any]:
        clean_rater = payload.rater_id.strip()
        if not clean_rater:
            raise DomainValidationError("Vui lòng nhập Tên/Mã chuyên gia đánh giá.")

        avg_score = round(
            (
                payload.layout_score
                + payload.aesthetics_score
                + payload.readability_score
                + payload.completeness_score
            )
            / 4.0,
            2,
        )

        saved = self.repo.add_rating_by_blind_code(
            blind_code=payload.blind_code,
            rater_id=clean_rater,
            layout_score=payload.layout_score,
            aesthetics_score=payload.aesthetics_score,
            readability_score=payload.readability_score,
            completeness_score=payload.completeness_score,
            average_rating=avg_score,
            comment=payload.comment.strip() if payload.comment and payload.comment.strip() else None,
        )
        if saved is None:
            raise ResourceNotFoundError(f"Không tìm thấy mẫu '{payload.blind_code}'.")
        return saved

    def get_rating_agreement(self) -> Dict[str, Any]:
        records = self.repo.list_human_rating_records()
        agreement_data = compute_agreement_from_records(records)

        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for r in records:
            key = str(r.get("blind_code") or r.get("run_id") or "")
            grouped.setdefault(key, []).append(
                {
                    "layout_score": r["layout_score"],
                    "aesthetics_score": r["aesthetics_score"],
                    "readability_score": r["readability_score"],
                    "completeness_score": r["completeness_score"],
                    "average_rating": r["average_rating"],
                }
            )

        consensus_rows: List[Dict[str, Any]] = []
        for s_code in sorted(grouped.keys()):
            c_res = calculate_sample_consensus(grouped[s_code])
            consensus_rows.append(
                {
                    "blind_code": s_code,
                    "rater_count": c_res["rater_count"],
                    "overall_avg": c_res["overall_avg"],
                    "overall_std": c_res["overall_std"],
                    "layout_stats": c_res["layout_stats"],
                    "aesthetics_stats": c_res["aesthetics_stats"],
                    "readability_stats": c_res["readability_stats"],
                    "completeness_stats": c_res["completeness_stats"],
                }
            )

        return sanitize_for_json(
            {
                "agreement": agreement_data,
                "consensus": consensus_rows,
            }
        )
