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
