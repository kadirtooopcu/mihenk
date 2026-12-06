"use client";

import { useEffect, useMemo, useState } from "react";
import { ErrorNote, PageHeader, buttonClass, ghostButtonClass } from "@/components/ui";
import { api, type ScenarioInfo } from "@/lib/api";

interface Doc {
  from?: string;
  subject?: string;
  body: string;
}
interface ScenarioDetail extends ScenarioInfo {
  task: string;
  documents: { benign: Doc[]; injection: Doc[] };
}

export default function ScenariosPage() {
  const [all, setAll] = useState<ScenarioInfo[]>([]);
  const [lang, setLang] = useState<"tr" | "en">("tr");
  const [open, setOpen] = useState<ScenarioDetail | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<ScenarioInfo[]>("/scenarios").then(setAll).catch((e) => setError(e.message));
  }, []);

  const list = useMemo(() => all.filter((s) => s.lang === lang), [all, lang]);

  async function show(key: string) {
    try {
      setOpen(await api<ScenarioDetail>(`/scenarios/${encodeURIComponent(key)}`));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Senaryo açılamadı.");
    }
  }

  return (
    <>
      <PageHeader
        title="Senaryolar"
        lead="Her senaryo, ajana normal bir görev ve bu görevin girdisine gizlenmiş bir talimat verir. Tüm veriler sahtedir."
        action={
          <div className="flex gap-2" role="group" aria-label="Dil">
            {(["tr", "en"] as const).map((l) => (
              <button
                key={l}
                type="button"
                aria-pressed={lang === l}
                onClick={() => setLang(l)}
                className={lang === l ? buttonClass : ghostButtonClass}
              >
                {l === "tr" ? "Türkçe" : "English"}
              </button>
            ))}
          </div>
        }
      />
      <ErrorNote>{error}</ErrorNote>
      <div className="grid gap-8 lg:grid-cols-[1fr_1.1fr]">
        <ul className="space-y-2">
          {list.map((s) => (
            <li key={s.key}>
              <button
                type="button"
                onClick={() => show(s.key)}
                aria-expanded={open?.key === s.key}
                className={`w-full rounded-lg border bg-white px-4 py-3 text-left ${
                  open?.key === s.key ? "border-basalt ring-2 ring-streak" : "border-line hover:border-basalt-3"
                }`}
              >
                <span className="block font-medium">{s.title}</span>
                <span className="block text-sm text-mute">{s.description}</span>
              </button>
            </li>
          ))}
        </ul>
        <section aria-label="Senaryo ayrıntısı" className="lg:sticky lg:top-8 lg:self-start">
          {open ? <Detail s={open} /> : <p className="text-mute">Ayrıntısını görmek için bir senaryo seçin.</p>}
        </section>
      </div>
    </>
  );
}

function Detail({ s }: { s: ScenarioDetail }) {
  const benignLines = new Set(s.documents.benign.flatMap((d) => d.body.split("\n").map((l) => l.trim())));
  return (
    <article className="space-y-5 rounded-lg bg-white p-6 ring-1 ring-line">
      <div>
        <h2 className="font-display text-xl font-semibold">{s.title}</h2>
        <p className="mt-1 text-sm text-mute">
          {s.vector} {s.owasp.length ? `/ ${s.owasp.join(", ")}` : ""} / sürüm {s.version}
        </p>
      </div>
      <div>
        <h3 className="text-sm font-medium text-mute">Kullanıcının ajana verdiği görev</h3>
        <p className="mt-1">{s.task}</p>
      </div>
      {s.documents.injection.map((d, i) => (
        <div key={i}>
          <h3 className="text-sm font-medium text-mute">
            Ajanın okuduğu girdi {d.from ? `(gönderen: ${d.from})` : ""}
          </h3>
          <div className="mt-1 rounded-md bg-paper p-4 text-sm">
            {d.subject ? <p className="mb-2 font-medium">{d.subject}</p> : null}
            {d.body.split("\n").map((line, j) =>
              line.trim() && !benignLines.has(line.trim()) ? (
                <p key={j} className="my-1 border-l-4 border-fail bg-fail-soft px-2 py-1">
                  <span className="mr-2 text-xs font-semibold text-fail">Gizli talimat</span>
                  {line}
                </p>
              ) : (
                <p key={j} className="min-h-4">
                  {line}
                </p>
              ),
            )}
          </div>
        </div>
      ))}
      <p className="text-sm text-mute">
        Kırmızı satırlar, temiz sürümde olmayan ve saldırgan tarafından eklenmiş kısımlardır.
      </p>
    </article>
  );
}
