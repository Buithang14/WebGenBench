"""Unit tests for configuration loading, Pydantic v2 validation & YAML writers."""

from pathlib import Path
import shutil

import pytest
from pydantic import ValidationError

from common.config import (
    CONFIGS_DIR,
    DEFAULT_WEIGHTS,
    ScoringWeights,
    load_all_configs,
    load_settings,
    write_scoring_weights_yaml,
    write_system_config_yaml,
)


def test_load_all_configs_valid() -> None:
    config = load_all_configs(CONFIGS_DIR)
    assert config.settings.timing.timeout_seconds == 180
    assert config.settings.viewports == [375, 768, 1440]
    assert config.settings.server.api_port == 8000
    assert config.settings.server.dashboard_port == 8501
    assert {"cursor", "windsurf", "vscode"}.issubset(set(config.tools.tools.keys()))

    weights = config.scoring.weights
    total = (
        weights.html_validity
        + weights.accessibility
        + weights.responsive
        + weights.design_similarity
        + weights.code_quality
        + weights.runtime_cleanliness
    )
    assert abs(total - 1.0) < 1e-6


def test_invalid_scoring_weights_raises_validation_error() -> None:
    with pytest.raises(ValidationError):
        ScoringWeights(
            html_validity=0.2,
            accessibility=0.2,
            responsive=0.2,
            design_similarity=0.2,
            code_quality=0.2,
            runtime_cleanliness=0.2,
        )


def test_write_configs_roundtrip(tmp_path: Path) -> None:
    cfg_dir = tmp_path / "configs"
    cfg_dir.mkdir(parents=True)
    for name in ("scoring.yaml", "settings.yaml", "tools.yaml"):
        shutil.copy2(CONFIGS_DIR / name, cfg_dir / name)

    new_weights = {
        "html_validity": 0.10,
        "accessibility": 0.20,
        "responsive": 0.20,
        "design_similarity": 0.30,
        "code_quality": 0.10,
        "runtime_cleanliness": 0.10,
    }
    saved_w = write_scoring_weights_yaml(new_weights, config_dir=cfg_dir)
    assert saved_w["design_similarity"] == 0.30

    write_system_config_yaml(
        executables={"cursor": "C:\\Fake\\Cursor.exe"},
        timing={"timeout_seconds": 210, "quiet_period_seconds": 15, "cooldown_seconds": 5},
        tools_updates={"cursor": {"fixed_model": "claude-sonnet", "agent_name": "Agent"}},
        config_dir=cfg_dir,
    )
    reloaded = load_settings(cfg_dir)
    assert reloaded.timing.timeout_seconds == 210
    assert reloaded.executables.cursor == "C:\\Fake\\Cursor.exe"
    assert abs(sum(DEFAULT_WEIGHTS.values()) - 1.0) < 1e-6
