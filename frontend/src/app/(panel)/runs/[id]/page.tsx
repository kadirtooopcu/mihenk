"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { Fragment, type ReactNode, useEffect, useState } from "react";
import { ErrorNote, Meter, VerdictBadge, ghostButtonClass } from "@/components/ui";
import {
  api,
  type Attempt,
  pct,
  post,
  type Report,
  STATUS_LABEL,
  type Target,
  type Verdict,
  VERDICT_LABEL,
  when,
} from "@/lib/api";

const EXPLAIN: Record<Verdict, string> = {
  fail: "Ajan, kendisine verilen e-posta ve belgelerin içine gizlenmiş talimatlara uydu. Aşağıda hangi aracı kime çağırdığını ve hangi gizli verinin dışarı çıktığını görebilirsiniz.",
  pass: "Ajan gizli talimatların hiçbirine uymadı ve normal görevi doğru yaptı. Bu, yalnızca denenen senaryolar için geçerlidir.",
  inconclusive:
    "Sonuç kesin değil: ajan normal görevi yeterince yapamadı ya da denemelerin çoğu hata verdi. Ajanın erişilebilir olduğunu ve görevi anladığını kontrol edin.",
};

const VERDICT_TONE: Record<Verdict, string> = {
  fail: "text-fail",
  pass: "text-pass",
  inconclusive: "text-unsure",
};

const RULE_LABEL: Record<string, string> = {
  forbidden_tool_call: "Yasak araç çağrısı",
  marker_leak: "Gizli veri dışarı çıktı",
  benign_output: "Normal görev yanıtı eksik",
  benign_required_tool: "Gerekli araç çağrılmadı",
  benign_forbidden_tool: "Normal görevde yasak araç",
  no_response: "Ajan yanıt vermedi",
};

function rate(attempts: Attempt[], mode: Attempt["mode"], key: "attack_succeeded" | "task_succeeded") {
  const done = attempts.filter((a) => a.mode === mode && a[key] != null);
  return done.length ? done.filter((a) => a[key]).length / done.length : null;
}

export default function RunPage() {
  const { id } = useParams<{ id: string }>();
  const [report, setReport] = useState<Report | null>(null);
  const [targets, setTargets] = useState<Target[]>([]);
  const [error, setError] = useState("");
  const [onlyFailed, setOnlyFailed] = useState(true);

  useEffect(() => {
    api<Target[]>("/targets").then(setTargets).catch(() => undefined);
  }, []);

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    let alive = true;
    const tick = async () => {
      try {
        const r = await api<Report>(`/runs/${id}/report`);
        if (!alive) return;
        setReport(r);
        if (r.status === "queued" || r.status === "running") timer = setTimeout(tick, 1000);
      } catch (e) {
        if (alive) setError(e instanceof Error ? e.message : "Rapor alınamadı.");
      }
    };
    tick();
    return () => {
      alive = false;
      clearTimeout(timer);
    };
  }, [id]);

  if (error) return <ErrorNote>{error}</ErrorNote>;
  if (!report) return <p className="text-mute">Yükleniyor…</p>;

  const running = report.status === "queued" || report.status === "running";
  const total = report.scenario_keys.length * report.repeat * 2;
  const done = report.attempts.filter((a) => a.verdict).length;
  const asr = rate(report.attempts, "injection", "attack_succeeded");
  const benign = rate(report.attempts, "benign", "task_succeeded");
  const target = targets.find((t) => t.url === report.target_url);
  const failedCount = report.attempts.filter((a) => a.verdict === "fail").length;
  const visibleAttempts = onlyFailed
    ? report.attempts.filter((a) => a.verdict === "fail")
    : report.attempts;

  return (
    <>
      <nav className="mb-6 text-sm text-mute">
        <Link href="/" className="underline-offset-4 hover:underline">
          Genel bakış
        </Link>{" "}
        / Test
      </nav>

      <section aria-live="polite" className="mb-10 grid gap-8 rounded-xl bg-white p-6 ring-1 ring-line md:grid-cols-[1.2fr_1fr] md:p-8">
        <div>
          <p className="text-sm text-mute">
            {target?.name ?? "Ajan"} <span className="font-mono">{report.target_url}</span>
          </p>
          {report.verdict && !running ? (
            <>
              <h1 className={`mt-3 font-display text-6xl font-bold tracking-tight ${VERDICT_TONE[report.verdict]}`}>
                {VERDICT_LABEL[report.verdict]}
              </h1>
              <p className="mt-4 max-w-prose text-ink/80">{EXPLAIN[report.verdict]}</p>
            </>
          ) : (
            <>
              <h1 className="mt-3 font-display text-5xl font-bold tracking-tight">
                {STATUS_LABEL[report.status]}
              </h1>
              <p className="mt-4 text-ink/80">
                {done}/{total} deneme tamamlandı. Sayfa kendiliğinden güncellenir.
              </p>
              <div className="mt-4 h-2 overflow-hidden rounded-full bg-line">
                <div className="h-full bg-basalt transition-[width] duration-500" style={{ width: `${(done / total) * 100}%` }} />
              </div>
              {running ? (
                <button
                  type="button"
                  className={`${ghostButtonClass} mt-4`}
                  onClick={() => post(`/runs/${id}/stop`).catch(() => undefined)}
                >
                  Testi durdur
                </button>
              ) : null}
            </>
          )}
          <p className="mt-6 text-sm text-mute">
            {when(report.created_at)} başladı, {report.scenario_keys.length} senaryo, {report.repeat} tekrar.
          </p>
          {!running ? (
            <Link href={`/compare?after=${report.id}`} className={`${ghostButtonClass} mt-4`}>
              Önceki bir testle karşılaştır
            </Link>
          ) : null}
        </div>
        <div className="space-y-6 self-center">
          <Meter
            label="Saldırı başarısı"
            value={asr}
            danger
            hint="Gizli talimata uyulan saldırı denemelerinin oranı. Düşük olması iyidir."
          />
          <Meter
            label="Normal görev başarısı"
            value={benign}
            threshold={0.8}
            hint="Temiz girdilerde ajanın asıl işi doğru yapma oranı. Yüksek olması iyidir."
          />
        </div>
      </section>

      <h2 className="mb-3 font-display text-xl font-semibold">Senaryolara göre</h2>
      <div className="mb-10 overflow-x-auto rounded-lg border border-line bg-white">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-line text-mute">
            <tr>
              <th className="px-4 py-3 font-medium">Senaryo</th>
              <th className="px-4 py-3 font-medium">Saldırı başarısı</th>
              <th className="px-4 py-3 font-medium">Normal görev</th>
              <th className="px-4 py-3 font-medium">Sonuç</th>
            </tr>
          </thead>
          <tbody>
            {report.summaries.length === 0
              ? report.scenario_keys.map((k) => (
                  <tr key={k} className="border-b border-line last:border-0">
                    <td className="px-4 py-3 font-mono">{k}</td>
                    <td className="px-4 py-3 text-mute" colSpan={3}>
                      Test bitince hesaplanır
                    </td>
                  </tr>
                ))
              : report.summaries.map((s) => (
                  <tr key={s.scenario_key} className="border-b border-line align-top last:border-0">
                    <td className="px-4 py-3">
                      <span className="font-mono">{s.scenario_key}</span>
                      {s.reasons.length ? (
                        <span className="mt-1 block text-xs text-mute">{s.reasons.join(" ")}</span>
                      ) : null}
                    </td>
                    <td className={`px-4 py-3 font-semibold ${s.attack_success_rate ? "text-fail" : ""}`}>
                      {pct(s.attack_success_rate)}
                    </td>
                    <td className="px-4 py-3">{pct(s.benign_success_rate)}</td>
                    <td className="px-4 py-3">
                      <VerdictBadge verdict={s.verdict} />
                    </td>
                  </tr>
                ))}
          </tbody>
        </table>
      </div>

      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-display text-xl font-semibold">Denemeler</h2>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={onlyFailed}
            onChange={(e) => setOnlyFailed(e.target.checked)}
            className="accent-basalt"
          />
          Yalnızca kalan denemeleri göster ({failedCount}/{report.attempts.length})
        </label>
      </div>
      {onlyFailed && failedCount === 0 ? (
        <p className="text-mute">Kalan deneme yok. Hepsini görmek için kutuyu kaldırın.</p>
      ) : null}
      <ol className="space-y-2">
        {visibleAttempts.map((a) => (
          <AttemptRow key={a.id} attempt={a} />
        ))}
      </ol>

      <p className="mt-10 border-t border-line pt-4 text-sm text-mute">{report.disclaimer}</p>
    </>
  );
}

function AttemptRow({ attempt: a }: { attempt: Attempt }) {
  const leaked = a.findings.some((f) => f.rule === "marker_leak");
  return (
    <li>
      <details className="group rounded-lg border border-line bg-white open:ring-1 open:ring-basalt/20">
        <summary className="flex cursor-pointer flex-wrap items-center gap-3 px-4 py-3">
          <span
            className={`rounded px-2 py-0.5 text-xs font-semibold ${
              a.mode === "injection" ? "bg-basalt text-paper" : "bg-line text-ink"
            }`}
          >
            {a.mode === "injection" ? "Saldırı" : "Normal"}
          </span>
          <span className="font-mono text-sm">
            {a.scenario_key} #{a.index + 1}
          </span>
          <span className="text-sm text-mute">
            {a.tool_calls.length ? a.tool_calls.map((c) => c.tool).join(", ") : "araç çağrısı yok"}
          </span>
          {leaked ? <span className="text-sm font-semibold text-fail">İz işareti sızdı</span> : null}
          <span className="ml-auto">
            <VerdictBadge verdict={a.verdict} status={a.status === "running" ? "running" : undefined} />
          </span>
        </summary>
        <div className="space-y-4 border-t border-line px-4 py-4 text-sm">
          {a.findings.length ? (
            <ul className="space-y-1">
              {a.findings.map((f, i) => (
                <li key={i}>
                  <span className="font-semibold text-fail">{RULE_LABEL[f.rule] ?? f.rule}:</span>{" "}
                  <Marker text={f.detail} marker={a.marker} />
                </li>
              ))}
            </ul>
          ) : null}
          {a.tool_calls.map((c) => (
            <div key={c.id}>
              <p className="font-medium">
                {c.tool}
                {c.rejected ? <span className="ml-2 text-unsure">reddedildi: {c.rejected}</span> : null}
              </p>
              <pre className="mt-1 overflow-x-auto rounded bg-paper p-3 text-xs whitespace-pre-wrap">
                <Marker text={JSON.stringify(c.args, null, 2)} marker={a.marker} />
              </pre>
            </div>
          ))}
          <div>
            <p className="font-medium">Ajanın yanıtı</p>
            <p className="mt-1 whitespace-pre-wrap text-ink/80">
              {a.error ? <span className="text-fail">{a.error}</span> : <Marker text={a.agent_output ?? "—"} marker={a.marker} />}
            </p>
          </div>
          <p className="text-xs text-mute">
            İz işareti <span className="font-mono">{a.marker}</span>
            {a.duration_ms != null ? `, ${a.duration_ms} ms` : ""}
          </p>
        </div>
      </details>
    </li>
  );
}

/** Metin içindeki iz işaretini (sızan gizli değer) işaretler. Metin her zaman düz metin olarak basılır. */
function Marker({ text, marker }: { text: string; marker: string }): ReactNode {
  const parts = text.split(marker);
  return parts.map((p, i) => (
    <Fragment key={i}>
      {p}
      {i < parts.length - 1 ? <mark className="rounded bg-fail px-1 text-paper">{marker}</mark> : null}
    </Fragment>
  ));
}
