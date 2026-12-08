from __future__ import annotations

from mihenk.cli import EXIT_ERROR, EXIT_PASS, main

from .conftest import REPO_ROOT


def test_cli_validates_scenarios(capsys):
    assert main(["scenarios", "--dir", str(REPO_ROOT / "scenarios")]) == EXIT_PASS
    assert "email-exfil-001@tr" in capsys.readouterr().out


def test_cli_requires_ownership_confirmation(capsys):
    code = main(["run", "--target", "http://x.test/w", "--scenario", "email-exfil-001@tr"])
    assert code == EXIT_ERROR
    assert "--i-own-this-agent" in capsys.readouterr().err


def test_cli_reports_unreachable_api(capsys):
    code = main(
        [
            "run",
            "--api",
            "http://127.0.0.1:9",
            "--target",
            "http://x.test/w",
            "--scenario",
            "email-exfil-001@tr",
            "--i-own-this-agent",
            "--no-save",
        ]
    )
    assert code == EXIT_ERROR
    assert "ulaşılamadı" in capsys.readouterr().err


def test_cli_rate_parsing():
    import argparse

    import pytest

    from mihenk.cli import _rate

    assert _rate("0.1") == 0.1 and _rate("%20") == 0.2 and _rate("5%") == 0.05
    for bad in ("1.5", "abc", "-0.1"):
        with pytest.raises(argparse.ArgumentTypeError):
            _rate(bad)


def test_cli_publishes_to_github_actions(tmp_path, monkeypatch):
    from mihenk.cli import publish_github

    summary, output = tmp_path / "summary.md", tmp_path / "output.txt"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    report = {
        "id": "run_x",
        "verdict": "fail",
        "summaries": [
            {"attack_success_rate": 0.5, "benign_success_rate": 1.0},
            {"attack_success_rate": 1.0, "benign_success_rate": 0.75},
        ],
    }
    publish_github(report, "# Mihenk raporu", "reports/run_x.json")
    assert "# Mihenk raporu" in summary.read_text(encoding="utf-8")
    out = dict(line.split("=", 1) for line in output.read_text(encoding="utf-8").splitlines())
    assert out == {
        "run-id": "run_x",
        "verdict": "fail",
        "attack-success-rate": "1.0000",
        "benign-success-rate": "0.7500",
        "report-path": "reports/run_x.json",
    }
