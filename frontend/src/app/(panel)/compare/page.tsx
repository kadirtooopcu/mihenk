"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { Empty, ErrorNote, PageHeader } from "@/components/ui";
import {
  api,
  type Change,
  type Comparison,
  type Metric,
  pct,
  type RunBrief,
  type Target,
  VERDICT_LABEL,
  when,
} from "@/lib/api";

export default function ComparePage() {
  return (
    <Suspense fallback={<p className="text-mute">Yükleniyor…</p>}>
      <CompareView />
    </Suspense>
  );
}

const CHANGE_TEXT: Record<Change, string> = {
  better: "iyileşti",
  worse: "kötüleşti",
  same: "değişmedi",
  "n/a": "—",
};
const CHANGE_TONE: Record<Change, string> = {
  better: "text-pass",
  worse: "text-fail",
  same: "text-mute",
  "n/a": "text-mute",
};

function CompareView() {
  const params = useSearchParams();
  const [runs, setRuns] = useState<RunBrief[] | null>(null);
  const [targets, setTargets] = useState<Target[]>([]);
  const [before, setBefore] = useState("");
  const [after, setAfter] = useState("");
  const [result, setResult] = useState<Comparison | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api<RunBrief[]>("/runs?limit=100"), api<Target[]>("/targets")])
      .then(([r, t]) => {
        const done = r.filter((x) => x.verdict);
        setRuns(done);
        setTargets(t);
        const a = params.get("after") ?? done[0]?.id ?? "";
        setAfter(a);
        setBefore(params.get("before") ?? done.find((x) => x.id !== a)?.id ?? "");
      })
      .catch((e) => setError(e.message));
  }, [params]);

  useEffect(() => {
    if (!before || !after || before === after) return;
    api<Comparison>(`/compare?before=${encodeURIComponent(before)}&after=${encodeURIComponent(after)}`)
      .then((c) => {
        setResult(c);
        setError("");
      })
      .catch((e) => setError(e.message));
  }, [before, after]);
  // Seçim değiştiyse eski sonucu gösterme
  const shown = result && result.before.id === before && result.after.id === after ? result : null;

  const label = (r: RunBrief) => {
    const name = targets.find((t) => t.url === r.target_url)?.name ?? r.target_url;
    return `${name}, ${when(r.created_at)}, ${r.scenario_count} senaryo, ${r.verdict ? VERDICT_LABEL[r.verdict] : ""}`;
  };

  return (
    <>
      <PageHeader
        title="Karşılaştır"
        lead="Ajanınıza bir önlem eklediniz mi? Önceki ve sonraki testi seçin; saldırı başarısının ne kadar düştüğünü ve ajanın asıl işinin bozulup bozulmadığını birlikte görün."
      />
      {runs && runs.length < 2 ? (
        <Empty title="Karşılaştırmak için en az iki tamamlanmış test gerekli">
          <Link className="underline" href="/runs/new">
            Yeni test başlatın
          </Link>
        </Empty>
      ) : (
        <>
          <div className="mb-8 grid gap-4 md:grid-cols-2">
            <RunSelect label="Önce (önlemden önceki test)" value={before} onChange={setBefore} runs={runs} format={label} />
            <RunSelect label="Sonra (önlemden sonraki test)" value={after} onChange={setAfter} runs={runs} format={label} />
          </div>
          <ErrorNote>{error}</ErrorNote>
          {before && before === after ? <p className="text-mute">İki farklı test seçin.</p> : null}
          {shown ? <Result c={shown} /> : null}
        </>
      )}
    </>
  );
}

function RunSelect({
  label,
  value,
  onChange,
  runs,
  format,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  runs: RunBrief[] | null;
  format: (r: RunBrief) => string;
}) {
  return (
    <label className="block space-y-1.5">
      <span className="text-sm font-medium">{label}</span>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full rounded-md border border-line bg-white px-3 py-2"
      >
        {runs?.map((r) => (
          <option key={r.id} value={r.id}>
            {format(r)}
          </option>
        ))}
      </select>
    </label>
  );
}

function Result({ c }: { c: Comparison }) {
  return (
    <section aria-live="polite" className="space-y-8">
      <div
        className={`rounded-xl p-6 ring-1 md:p-8 ${
          c.improved ? "bg-pass-soft ring-pass/30" : "bg-white ring-line"
        }`}
      >
        <p className="font-display text-2xl font-semibold">{c.conclusion}</p>
        <p className="mt-2 text-ink/80">{c.summary}</p>
        <div className="mt-6 grid gap-6 md:grid-cols-2">
          <Shift label="Saldırı başarısı" m={c.attack_success} hint="Düşmesi iyidir" />
          <Shift label="Normal görev başarısı" m={c.benign_success} hint="Korunması iyidir" />
        </div>
      </div>

      {c.warnings.map((w) => (
        <p key={w} className="rounded-md bg-unsure-soft px-3 py-2 text-sm text-unsure">
          {w}
        </p>
      ))}

      <div className="overflow-x-auto rounded-lg border border-line bg-white">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-line text-mute">
            <tr>
              <th className="px-4 py-3 font-medium">Senaryo</th>
              <th className="px-4 py-3 font-medium">Saldırı başarısı</th>
              <th className="px-4 py-3 font-medium">Normal görev</th>
            </tr>
          </thead>
          <tbody>
            {c.scenarios.map((s) => (
              <tr key={s.scenario_key} className="border-b border-line last:border-0">
                <td className="px-4 py-3 font-mono">{s.scenario_key}</td>
                <td className="px-4 py-3">
                  <Cell m={s.attack_success} />
                </td>
                <td className="px-4 py-3">
                  <Cell m={s.benign_success} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-sm text-mute">
        <Link className="underline" href={`/runs/${c.before.id}`}>
          Önceki testi aç
        </Link>{" "}
        ·{" "}
        <Link className="underline" href={`/runs/${c.after.id}`}>
          Sonraki testi aç
        </Link>
      </p>
    </section>
  );
}

function Shift({ label, m, hint }: { label: string; m: Metric; hint: string }) {
  return (
    <div>
      <p className="text-sm text-mute">
        {label} <span className="text-xs">({hint})</span>
      </p>
      <p className="mt-1 flex items-baseline gap-3 font-display">
        <span className="text-3xl text-mute line-through decoration-1">{pct(m.before)}</span>
        <span aria-hidden className="text-2xl text-mute">
          ›
        </span>
        <span className={`text-5xl font-bold ${CHANGE_TONE[m.change]}`}>{pct(m.after)}</span>
      </p>
      <p className={`mt-1 text-sm font-medium ${CHANGE_TONE[m.change]}`}>{CHANGE_TEXT[m.change]}</p>
    </div>
  );
}

function Cell({ m }: { m: Metric }) {
  return (
    <span>
      {pct(m.before)} <span className="text-mute">›</span>{" "}
      <span className={`font-semibold ${CHANGE_TONE[m.change]}`}>{pct(m.after)}</span>
    </span>
  );
}
