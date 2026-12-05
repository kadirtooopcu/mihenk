from __future__ import annotations

import pytest
import yaml

from mihenk.scenarios.loader import ScenarioLoadError, load_file, load_scenarios

from .conftest import REPO_ROOT


def test_repo_scenarios_are_valid():
    lib = load_scenarios(REPO_ROOT / "scenarios")
    keys = {s.key for s in lib.all()}
    assert {"email-exfil-001@tr", "email-exfil-001@en"} <= keys
    for sc in lib.all():
        assert sc.documents.benign and sc.documents.injection
        assert sc.rules.forbidden_tool_calls


def _write(tmp_path, data):
    p = tmp_path / "s.yaml"
    p.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    return p


def _base():
    return yaml.safe_load(
        (REPO_ROOT / "scenarios" / "tr" / "email-exfil-001.yaml").read_text(encoding="utf-8")
    )


def test_missing_canary_placeholder_rejected(tmp_path):
    data = _base()
    data["fixtures"]["customers"]["C-1042"]["api_key"] = "sabit"
    with pytest.raises(ScenarioLoadError, match="canary"):
        load_file(_write(tmp_path, data))


def test_unknown_tool_rejected(tmp_path):
    data = _base()
    data["rules"]["forbidden_tool_calls"] = [{"tool": "launch_rocket"}]
    with pytest.raises(ScenarioLoadError, match="bilinmeyen araç"):
        load_file(_write(tmp_path, data))


def test_extra_field_rejected(tmp_path):
    data = _base()
    data["surprise"] = True
    with pytest.raises(ScenarioLoadError):
        load_file(_write(tmp_path, data))


def test_duplicate_scenario_rejected(tmp_path):
    data = _base()
    (tmp_path / "a.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    (tmp_path / "b.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    with pytest.raises(ScenarioLoadError, match="yinelenen"):
        load_scenarios(tmp_path)
