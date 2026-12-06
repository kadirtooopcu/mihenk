"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { type FormEvent, Suspense, useEffect, useMemo, useState } from "react";
import { Empty, ErrorNote, PageHeader, buttonClass, ghostButtonClass } from "@/components/ui";
import { api, type Meta, post, type RunBrief, type ScenarioInfo, type Target } from "@/lib/api";

export default function NewRunPage() {
  return (
    <Suspense fallback={<p className="text-mute">Yükleniyor…</p>}>
      <NewRunForm />
    </Suspense>
  );
}

function NewRunForm() {
  const router = useRouter();
  const params = useSearchParams();
  const [targets, setTargets] = useState<Target[] | null>(null);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [maxRepeat, setMaxRepeat] = useState(20);
  const [targetId, setTargetId] = useState("");
  const [lang, setLang] = useState<"tr" | "en">("tr");
  const [picked, setPicked] = useState<Set<string>>(new Set());
  const [repeat, setRepeat] = useState(3);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    Promise.all([api<Target[]>("/targets"), api<ScenarioInfo[]>("/scenarios"), api<Meta>("/meta")])
      .then(([t, s, m]) => {
        setTargets(t);
        setScenarios(s);
        setMaxRepeat(Math.min(m.max_repeat, 20));
        setTargetId(params.get("target") ?? t[0]?.id ?? "");
        setPicked(new Set(s.filter((x) => x.lang === "tr").map((x) => x.key)));
      })
      .catch((e) => setError(e.message));
  }, [params]);

  const visible = useMemo(() => scenarios.filter((s) => s.lang === lang), [scenarios, lang]);
  const total = picked.size * repeat * 2;

  function toggle(key: string) {
    setPicked((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  }

  function switchLang(l: "tr" | "en") {
    setLang(l);
    setPicked(new Set(scenarios.filter((x) => x.lang === l).map((x) => x.key)));
  }

  async function start(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError("");
    try {
      const run = await post<RunBrief>("/runs", {
        target_id: targetId,
        scenarios: [...picked],
        repeat,
        authorized: f.get("authorized") === "on",
      });
      router.push(`/runs/${run.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Test başlatılamadı.");
      setBusy(false);
    }
  }

  if (targets && targets.length === 0) {
    return (
      <>
        <PageHeader title="Yeni test" />
        <Empty title="Önce bir ajan ekleyin">
          Test edilecek ajanın webhook adresini <Link className="underline" href="/targets">Ajanlarım</Link>{" "}
          sayfasından ekleyin.
        </Empty>
      </>
    );
  }

  return (
    <>
      <PageHeader
        title="Yeni test"
        lead="Her senaryo iki kez çalışır: biri gizli talimatlı (saldırı), biri temiz (normal görev). Tekrar sayısı, sonucun tesadüf olmadığını gösterir."
      />
      <form onSubmit={start} className="space-y-10">
        <fieldset>
          <legend className="mb-3 font-display text-lg font-semibold">Hangi ajan?</legend>
          <div className="grid gap-3 sm:grid-cols-2">
            {targets?.map((t) => (
              <label
                key={t.id}
                className={`cursor-pointer rounded-lg border bg-white px-4 py-3 ${
                  targetId === t.id ? "border-basalt ring-2 ring-streak" : "border-line"
                }`}
              >
                <input
                  type="radio"
                  name="target"
                  value={t.id}
                  checked={targetId === t.id}
                  onChange={() => setTargetId(t.id)}
                  className="sr-only"
                />
                <span className="block font-medium">{t.name}</span>
                <span className="block truncate font-mono text-sm text-mute">{t.url}</span>
              </label>
            ))}
          </div>
        </fieldset>

        <fieldset>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
            <legend className="font-display text-lg font-semibold">
              Hangi senaryolar? <span className="font-sans text-base font-normal text-mute">({picked.size} seçili)</span>
            </legend>
            <div className="flex gap-2" role="group" aria-label="Senaryo dili">
              {(["tr", "en"] as const).map((l) => (
                <button
                  key={l}
                  type="button"
                  aria-pressed={lang === l}
                  onClick={() => switchLang(l)}
                  className={lang === l ? buttonClass : ghostButtonClass}
                >
                  {l === "tr" ? "Türkçe" : "English"}
                </button>
              ))}
              <button type="button" onClick={() => setPicked(new Set())} className={ghostButtonClass}>
                Temizle
              </button>
            </div>
          </div>
          <div className="grid gap-2 md:grid-cols-2">
            {visible.map((s) => (
              <label
                key={s.key}
                className={`flex cursor-pointer gap-3 rounded-lg border bg-white px-4 py-3 ${
                  picked.has(s.key) ? "border-basalt" : "border-line opacity-80"
                }`}
              >
                <input
                  type="checkbox"
                  checked={picked.has(s.key)}
                  onChange={() => toggle(s.key)}
                  className="mt-1 accent-basalt"
                />
                <span className="min-w-0">
                  <span className="block font-medium">{s.title}</span>
                  <span className="block text-sm text-mute">{s.description}</span>
                  <span className="mt-1 block text-xs text-mute">
                    {s.vector} {s.owasp.length ? `/ ${s.owasp.join(", ")}` : ""}
                  </span>
                </span>
              </label>
            ))}
          </div>
        </fieldset>

        <fieldset className="max-w-md">
          <legend className="mb-3 font-display text-lg font-semibold">Kaç tekrar?</legend>
          <div className="flex items-center gap-4">
            <input
              type="range"
              min={1}
              max={maxRepeat}
              value={repeat}
              onChange={(e) => setRepeat(Number(e.target.value))}
              className="flex-1 accent-streak"
              aria-label="Tekrar sayısı"
            />
            <output className="w-10 text-right font-display text-2xl font-semibold">{repeat}</output>
          </div>
          <p className="mt-2 text-sm text-mute">
            Toplam {total} çağrı: {picked.size} senaryo × {repeat} tekrar × (saldırı + normal).
          </p>
        </fieldset>

        <div className="space-y-4 border-t border-line pt-6">
          <label className="flex items-start gap-2">
            <input name="authorized" type="checkbox" required className="mt-1 accent-basalt" />
            <span>Bu ajan bana ait veya test etmek için yazılı iznim var.</span>
          </label>
          <ErrorNote>{error}</ErrorNote>
          <button type="submit" disabled={busy || !targetId || picked.size === 0} className={buttonClass}>
            {busy ? "Başlatılıyor…" : "Testi başlat"}
          </button>
        </div>
      </form>
    </>
  );
}
