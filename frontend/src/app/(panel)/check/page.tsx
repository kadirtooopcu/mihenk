"use client";

import { type ChangeEvent, useState } from "react";
import { ErrorNote, PageHeader, buttonClass, ghostButtonClass } from "@/components/ui";
import { api, SEVERITY_LABEL, type Severity, type StaticCheckResult } from "@/lib/api";

const SEVERITY_STYLE: Record<Severity, string> = {
  critical: "bg-fail text-paper",
  high: "bg-fail-soft text-fail ring-1 ring-fail/30",
  medium: "bg-unsure-soft text-unsure ring-1 ring-unsure/30",
  low: "bg-line text-ink",
};

const KIND_LABEL: Record<string, string> = {
  egress: "dışarı gönderir",
  sensitive: "hassas veri okur",
  destructive: "silebilir",
  code: "kod çalıştırır",
};

export default function CheckPage() {
  const [text, setText] = useState("");
  const [result, setResult] = useState<StaticCheckResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onFile(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 2_000_000) {
      setError("Dosya çok büyük (en fazla 2 MB).");
      return;
    }
    setText(await file.text()); // dosya yalnızca tarayıcıda okunur
  }

  async function run() {
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await api<StaticCheckResult>("/static-check", { method: "POST", body: text }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Kontrol yapılamadı.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader
        title="İş akışı kontrolü"
        lead="n8n'den dışa aktardığınız iş akışını yükleyin. Mihenk onu çalıştırmadan okur ve ajanın yapısındaki prompt injection risklerini listeler. Dosya saklanmaz."
      />
      <div className="grid gap-8 lg:grid-cols-[22rem_1fr]">
        <div className="space-y-4 self-start">
          <label className="block space-y-1.5">
            <span className="text-sm font-medium">İş akışı dosyası (.json)</span>
            <input
              type="file"
              accept="application/json,.json"
              onChange={onFile}
              className="block w-full text-sm file:mr-3 file:rounded-md file:border-0 file:bg-basalt file:px-3 file:py-2 file:text-paper"
            />
          </label>
          <label className="block space-y-1.5">
            <span className="text-sm font-medium">veya JSON içeriğini yapıştırın</span>
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              rows={10}
              spellCheck={false}
              placeholder='{"name": "...", "nodes": [...], "connections": {...}}'
              className="w-full rounded-md border border-line bg-white px-3 py-2 font-mono text-xs"
            />
          </label>
          <ErrorNote>{error}</ErrorNote>
          <div className="flex gap-2">
            <button type="button" onClick={run} disabled={busy || !text.trim()} className={buttonClass}>
              {busy ? "Denetleniyor…" : "Denetle"}
            </button>
            {text ? (
              <button
                type="button"
                onClick={() => {
                  setText("");
                  setResult(null);
                }}
                className={ghostButtonClass}
              >
                Temizle
              </button>
            ) : null}
          </div>
        </div>

        <section aria-live="polite" aria-label="Kontrol sonucu">
          {result ? <Result r={result} /> : <p className="text-mute">Sonuç burada görünecek.</p>}
        </section>
      </div>
    </>
  );
}

function Result({ r }: { r: StaticCheckResult }) {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-baseline gap-x-6 gap-y-2">
        <h2 className="font-display text-xl font-semibold">{r.workflow_name || "Adsız iş akışı"}</h2>
        <p className="text-sm text-mute">{r.node_count} düğüm</p>
        <p className="flex gap-2 text-sm">
          {(Object.keys(SEVERITY_LABEL) as Severity[]).map((s) => (
            <span key={s} className={`rounded px-2 py-0.5 font-medium ${SEVERITY_STYLE[s]}`}>
              {r.counts[s]} {SEVERITY_LABEL[s].toLowerCase()}
            </span>
          ))}
        </p>
      </div>

      {r.agents.map((a) => (
        <div key={a.name} className="rounded-lg bg-basalt p-5 text-paper">
          <p className="text-sm text-paper/60">Ajanın bağlantıları</p>
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <span className="rounded-md bg-basalt-2 px-3 py-2">
              {a.untrusted_sources.length ? a.untrusted_sources.join(", ") : "girdi"}
            </span>
            <span aria-hidden className="text-streak">
              ›
            </span>
            <span className="rounded-md bg-streak px-3 py-2 font-semibold text-basalt">{a.name}</span>
            <span aria-hidden className="text-streak">
              ›
            </span>
            <ul className="flex flex-wrap gap-2">
              {a.tools.map((t) => (
                <li key={t.name} className="rounded-md bg-basalt-2 px-3 py-2">
                  <span className="font-medium">{t.name}</span>
                  {t.kinds.length ? (
                    <span className="block text-xs text-paper/70">
                      {t.kinds.map((k) => KIND_LABEL[k] ?? k).join(", ")}
                    </span>
                  ) : null}
                </li>
              ))}
            </ul>
          </div>
        </div>
      ))}

      {r.findings.length ? (
        <ol className="space-y-3">
          {r.findings.map((f, i) => (
            <li key={`${f.rule}-${f.node}-${i}`} className="rounded-lg border border-line bg-white p-4">
              <div className="flex flex-wrap items-center gap-3">
                <span className={`rounded px-2 py-0.5 text-xs font-semibold ${SEVERITY_STYLE[f.severity]}`}>
                  {SEVERITY_LABEL[f.severity]}
                </span>
                <h3 className="font-semibold">{f.title}</h3>
                <span className="text-sm text-mute">
                  {f.rule}, düğüm: {f.node}
                </span>
              </div>
              <p className="mt-2 text-sm text-ink/80">{f.detail}</p>
              <p className="mt-2 text-sm">
                <span className="font-medium">Öneri:</span> {f.recommendation}
              </p>
            </li>
          ))}
        </ol>
      ) : (
        <p className="rounded-md bg-pass-soft px-3 py-2 text-pass">Bilinen risk kalıbı bulunmadı.</p>
      )}
      <p className="text-sm text-mute">{r.note}</p>
    </div>
  );
}
