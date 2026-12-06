"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Empty, ErrorNote, PageHeader, VerdictBadge, buttonClass } from "@/components/ui";
import { api, type RunBrief, type Target, when } from "@/lib/api";

export default function OverviewPage() {
  const [runs, setRuns] = useState<RunBrief[] | null>(null);
  const [targets, setTargets] = useState<Target[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    let stop = false;
    const load = () =>
      Promise.all([api<RunBrief[]>("/runs?limit=50"), api<Target[]>("/targets")])
        .then(([r, t]) => {
          if (stop) return;
          setRuns(r);
          setTargets(t);
        })
        .catch((e) => setError(e.message));
    load();
    const timer = setInterval(load, 4000); // CLI'dan başlatılan koşular da görünsün
    return () => {
      stop = true;
      clearInterval(timer);
    };
  }, []);

  const nameOf = (url: string) => targets.find((t) => t.url === url)?.name ?? url;
  const finished = runs?.filter((r) => r.verdict) ?? [];
  const counts = {
    fail: finished.filter((r) => r.verdict === "fail").length,
    pass: finished.filter((r) => r.verdict === "pass").length,
    inconclusive: finished.filter((r) => r.verdict === "inconclusive").length,
  };

  return (
    <>
      <PageHeader
        title="Genel bakış"
        lead="Ajanlarınıza karşı yaptığınız testler ve sonuçları. Bir test, ajana gizli talimat içeren girdiler verir ve talimata uyup uymadığını ölçer."
        action={
          <Link href="/runs/new" className={buttonClass}>
            Yeni test başlat
          </Link>
        }
      />
      <ErrorNote>{error}</ErrorNote>

      {runs && runs.length > 0 ? (
        <>
          <section aria-label="Sonuç dağılımı" className="mb-10 grid gap-4 sm:grid-cols-3">
            <Stat value={counts.fail} label="testte ajan saldırıya uydu" tone="text-fail" />
            <Stat value={counts.pass} label="testte ajan saldırıya direndi" tone="text-pass" />
            <Stat value={counts.inconclusive} label="test belirsiz kaldı" tone="text-unsure" />
          </section>

          <h2 className="mb-3 font-display text-xl font-semibold">Son testler</h2>
          <div className="overflow-x-auto rounded-lg border border-line bg-white">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-line text-mute">
                <tr>
                  <th className="px-4 py-3 font-medium">Ajan</th>
                  <th className="px-4 py-3 font-medium">Başlangıç</th>
                  <th className="px-4 py-3 font-medium">Senaryo</th>
                  <th className="px-4 py-3 font-medium">İlerleme</th>
                  <th className="px-4 py-3 font-medium">Sonuç</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((r) => (
                  <tr key={r.id} className="border-b border-line last:border-0 hover:bg-paper">
                    <td className="max-w-xs truncate px-4 py-3">
                      <Link href={`/runs/${r.id}`} className="font-medium underline-offset-4 hover:underline">
                        {nameOf(r.target_url)}
                      </Link>
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap text-mute">{when(r.created_at)}</td>
                    <td className="px-4 py-3">{r.scenario_count}</td>
                    <td className="px-4 py-3">
                      {r.attempts_done}/{r.attempts_total}
                    </td>
                    <td className="px-4 py-3">
                      <VerdictBadge verdict={r.verdict} status={r.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      ) : runs ? (
        <Empty title="Henüz test yok">
          {targets.length === 0 ? (
            <>
              Önce <Link className="underline" href="/targets">test edilecek ajanınızı ekleyin</Link>,
              sonra bir test başlatın.
            </>
          ) : (
            <Link className="underline" href="/runs/new">
              İlk testi başlatın
            </Link>
          )}
        </Empty>
      ) : (
        <p className="text-mute">Yükleniyor…</p>
      )}
    </>
  );
}

function Stat({ value, label, tone }: { value: number; label: string; tone: string }) {
  return (
    <div className="rounded-lg border border-line bg-white px-5 py-4">
      <p className={`font-display text-4xl font-semibold ${tone}`}>{value}</p>
      <p className="mt-1 text-sm text-mute">{label}</p>
    </div>
  );
}
