"""Validated YAML writers for scoring.yaml, settings.yaml and tools.yaml."""

from pathlib import Path
from typing import Any, Dict

import yaml

from common.config.loader import (
    ScoringWeights,
    SettingsConfig,
    TimingConfig,
    ToolsConfig,
)
from common.config.paths import CONFIGS_DIR


DEFAULT_WEIGHTS: Dict[str, float] = {
    "html_validity": 0.15,
    "accessibility": 0.20,
    "responsive": 0.20,
    "design_similarity": 0.25,
    "code_quality": 0.10,
    "runtime_cleanliness": 0.10,
}


def write_scoring_weights_yaml(
    weights: Dict[str, float],
    config_dir: Path = CONFIGS_DIR,
) -> Dict[str, float]:
    """Xác thực tổng trọng số = 1.0 qua Pydantic ScoringWeights và lưu configs/scoring.yaml."""
    validated = ScoringWeights.model_validate(weights)
    weights_dict = validated.model_dump()
    scoring_path = Path(config_dir) / "scoring.yaml"
    scoring_path.parent.mkdir(parents=True, exist_ok=True)
    with open(scoring_path, "w", encoding="utf-8") as f:
        yaml.dump({"weights": weights_dict}, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
    return weights_dict


def write_system_config_yaml(
    executables: Dict[str, str],
    timing: Dict[str, int],
    tools_updates: Dict[str, Dict[str, str]],
    config_dir: Path = CONFIGS_DIR,
) -> Dict[str, Any]:
    """Cập nhật configs/settings.yaml và configs/tools.yaml sau khi xác thực bằng Pydantic v2."""
    cfg_dir = Path(config_dir)
    settings_path = cfg_dir / "settings.yaml"
    tools_path = cfg_dir / "tools.yaml"

    with open(settings_path, "r", encoding="utf-8") as f:
        settings_raw = yaml.safe_load(f) or {}
    with open(tools_path, "r", encoding="utf-8") as f:
        tools_raw = yaml.safe_load(f) or {}

    new_settings = dict(settings_raw)
    new_settings["executables"] = {
        **settings_raw.get("executables", {}),
        **{k: str(v).strip() for k, v in executables.items()},
    }
    validated_timing = TimingConfig.model_validate(timing)
    new_settings["timing"] = validated_timing.model_dump()
    SettingsConfig.model_validate(new_settings)

    tools_dict = dict(tools_raw.get("tools", {}))
    for ide_key, fields in tools_updates.items():
        if ide_key in tools_dict:
            entry = dict(tools_dict[ide_key])
            if "fixed_model" in fields:
                entry["fixed_model"] = str(fields["fixed_model"]).strip()
            if "agent_name" in fields:
                entry["agent_name"] = str(fields["agent_name"]).strip()
            tools_dict[ide_key] = entry
    new_tools = {"tools": tools_dict}
    ToolsConfig.model_validate(new_tools)

    with open(settings_path, "w", encoding="utf-8") as f:
        yaml.dump(new_settings, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
    with open(tools_path, "w", encoding="utf-8") as f:
        yaml.dump(new_tools, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    return {"settings": new_settings, "tools": tools_dict}
