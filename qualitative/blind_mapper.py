"""qualitative/blind_mapper.py
Module quản lý cơ chế gán nhãn ẩn danh (Blind Mapping) cho các lần chạy (Runs)
phục vụ đánh giá định tính của con người mà không bị thiên kiến thương hiệu IDE.
"""

import random
from typing import Dict, Any, List, Optional, Sequence
from storage.db_manager import DBManager
from storage.models import Run
from config.logger import logger


def assign_blind_codes(run_records: Sequence[Any], seed: int = 42) -> List[Any]:
    """Gán mã ẩn danh ngẫu nhiên (shuffled với seed cố định) theo định dạng 'Sample #001' -> 'Sample #NNN'.

    Đảm bảo:
    - Tái lập chính xác cùng một ánh xạ với cùng giá trị seed.
    - Thứ tự Sample #xxx được xáo trộn hoàn toàn, không để lộ tên IDE, thứ tự Task hay điều kiện Prompt.
    - Hỗ trợ cả danh sách dict lẫn đối tượng ORM Run.
    """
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


class BlindMapper:
    """Quản lý việc ánh xạ giữa Run ID và Mã Ẩn Danh (Blind Code)."""

    def __init__(self, db_manager: Optional[DBManager] = None):
        self.db = db_manager or DBManager()

    def ensure_blind_codes_assigned(self, seed: int = 42) -> int:
        """Kiểm tra và gán mã Sample #001, Sample #002... cho các Run trong CSDL nếu chưa có."""
        updated_count = 0
        with self.db.get_session() as session:
            runs: List[Run] = session.query(Run).order_by(Run.id.asc()).all()
            existing_codes = {r.blind_code for r in runs if r.blind_code}
            missing_runs = [r for r in runs if not r.blind_code]

            if missing_runs:
                next_num = 1
                new_codes: List[str] = []
                while len(new_codes) < len(missing_runs):
                    candidate = f"Sample #{next_num:03d}"
                    if candidate not in existing_codes:
                        new_codes.append(candidate)
                        existing_codes.add(candidate)
                    next_num += 1

                rng = random.Random(seed)
                rng.shuffle(new_codes)
                for r, code in zip(missing_runs, new_codes):
                    r.blind_code = code
                    updated_count += 1
            session.commit()

        if updated_count > 0:
            logger.info(f"Đã gán mã ẩn danh mới cho {updated_count} lượt chạy.")
        return updated_count

    def get_blind_sample_list(self) -> List[Dict[str, Any]]:
        """Lấy danh sách các mẫu ẩn danh cùng dữ liệu phục vụ hiển thị cho người chấm."""
        self.ensure_blind_codes_assigned()
        samples = []
        with self.db.get_session() as session:
            runs: List[Run] = session.query(Run).all()
            for r in runs:
                # Chỉ lấy các thông tin không để lộ IDE hoặc điều kiện
                samples.append({
                    "blind_code": r.blind_code or r.id,
                    "run_id": r.id,
                    "task_id": r.task_id,
                    "status": r.status,
                    "has_project": r.project is not None,
                })
        return sorted(samples, key=lambda x: x["blind_code"])

    def reveal_identity(self, blind_code: str) -> Optional[Dict[str, Any]]:
        """Giải mã thông tin thật của một mẫu ẩn danh (Chỉ dùng khi hoàn tất chấm điểm)."""
        with self.db.get_session() as session:
            run: Optional[Run] = session.query(Run).filter(Run.blind_code == blind_code).first()
            if not run:
                return None
            return {
                "blind_code": run.blind_code,
                "run_id": run.id,
                "ide_name": run.ide_name,
                "agent_name": run.agent_name,
                "prompt_condition": run.prompt_condition,
                "task_id": run.task_id,
                "total_score": run.score.weighted_total_score if run.score else None,
            }
