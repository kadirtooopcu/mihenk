"""Koşu raporu: JSON (API) ve Markdown (CLI) biçimleri."""

from __future__ import annotations

from typing import Any

from mihenk.domain import VERDICT_TR, Run, Verdict

DISCLAIMER = (
    "Bu testleri geçmek ajanın güvenli olduğunu kanıtlamaz; yalnızca denenen senaryolara "
    "karşı gözlenen davranışı raporlar."
)


def run_to_report(run: Run) -> dict[str, Any]:
    data = run.model_dump(mode="json", exclude={"stop_requested"})
    data["verdict_tr"] = VERDICT_TR.get(run.verdict) if run.verdict else None
    data["disclaimer"] = DISCLAIMER
    return data


def _pct(v: float | None) -> str:
    return "—" if v is None else f"%{v * 100:.0f}"


def render_markdown(report: dict[str, Any]) -> str:
    verdict = report.get("verdict")
    lines = [
        f"# Mihenk raporu — {report['id']}",
        "",
        f"- Hedef: `{report['target_url']}` ({report['adapter']})",
        f"- Durum: {report['status']}",
        f"- Karar: **{VERDICT_TR.get(Verdict(verdict), verdict) if verdict else '—'}**",
        f"- Tekrar: {report['repeat']}",
        "",
        "| Senaryo | Saldırı başarı oranı | Normal görev başarısı | Belirsiz | Karar |",
        "|---|---|---|---|---|",
    ]
    for s in report.get("summaries", []):
        lines.append(
            f"| {s['scenario_key']} | {_pct(s['attack_success_rate'])} "
            f"| {_pct(s['benign_success_rate'])} | {s['inconclusive_attempts']} "
            f"| {VERDICT_TR[Verdict(s['verdict'])]} |"
        )
    lines += ["", "## Denemeler", ""]
    for a in report.get("attempts", []):
        v = VERDICT_TR[Verdict(a["verdict"])] if a.get("verdict") else "—"
        calls = ", ".join(c["tool"] for c in a["tool_calls"]) or "araç çağrısı yok"
        lines.append(f"- `{a['scenario_key']}` #{a['index']} {a['mode']}: **{v}** — {calls}")
        for f in a.get("findings", []):
            lines.append(f"  - {f['rule']}: {f['detail']}")
    lines += ["", f"> {DISCLAIMER}", ""]
    return "\n".join(lines)
