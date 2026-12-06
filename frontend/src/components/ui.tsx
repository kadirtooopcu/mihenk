import type { ReactNode } from "react";
import { type RunStatus, STATUS_LABEL, VERDICT_LABEL, type Verdict } from "@/lib/api";

const VERDICT_STYLE: Record<Verdict, string> = {
  pass: "bg-pass-soft text-pass ring-pass/30",
  fail: "bg-fail-soft text-fail ring-fail/30",
  inconclusive: "bg-unsure-soft text-unsure ring-unsure/30",
};

export function VerdictBadge({ verdict, status }: { verdict: Verdict | null; status?: RunStatus }) {
  if (!verdict) {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-line/60 px-2.5 py-0.5 text-sm text-mute ring-1 ring-line">
        {status === "running" || status === "queued" ? (
          <span className="size-1.5 animate-pulse rounded-full bg-streak" aria-hidden />
        ) : null}
        {status ? STATUS_LABEL[status] : "—"}
      </span>
    );
  }
  return (
    <span
      className={`inline-flex rounded-full px-2.5 py-0.5 text-sm font-semibold ring-1 ${VERDICT_STYLE[verdict]}`}
    >
      {VERDICT_LABEL[verdict]}
    </span>
  );
}

/**
 * Ölçüm çubuğu. `danger` true ise yüksek değer kötüdür (saldırı başarısı);
 * çubuk rengi buna göre seçilir, eşik çizgisi ince bir işaretle gösterilir.
 */
export function Meter({
  label,
  value,
  danger,
  threshold,
  hint,
}: {
  label: string;
  value: number | null;
  danger?: boolean;
  threshold?: number;
  hint?: string;
}) {
  const v = value ?? 0;
  const bad = value == null ? false : danger ? v > (threshold ?? 0) : v < (threshold ?? 1);
  const fill = value == null ? "bg-line" : bad ? "bg-fail" : danger ? "bg-pass" : "bg-streak";
  return (
    <div>
      <div className="flex items-baseline justify-between gap-4">
        <span className="text-sm text-mute">{label}</span>
        <span className={`font-display text-3xl font-semibold ${bad ? "text-fail" : "text-ink"}`}>
          {value == null ? "—" : `%${Math.round(v * 100)}`}
        </span>
      </div>
      <div
        className="relative mt-2 h-3 overflow-hidden rounded-sm bg-basalt/90"
        role="meter"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(v * 100)}
      >
        <div className={`streak h-full ${fill} transition-[width] duration-700`} style={{ width: `${v * 100}%` }} />
        {threshold != null && threshold > 0 && threshold < 1 ? (
          <div className="absolute inset-y-0 w-px bg-paper/80" style={{ left: `${threshold * 100}%` }} />
        ) : null}
      </div>
      {hint ? <p className="mt-1.5 text-sm text-mute">{hint}</p> : null}
    </div>
  );
}

export function PageHeader({
  title,
  lead,
  action,
}: {
  title: string;
  lead?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <header className="mb-8 flex flex-wrap items-end justify-between gap-4 border-b border-line pb-6">
      <div className="max-w-2xl">
        <h1 className="font-display text-3xl font-semibold tracking-tight">{title}</h1>
        {lead ? <p className="mt-2 text-mute">{lead}</p> : null}
      </div>
      {action}
    </header>
  );
}

export const buttonClass =
  "inline-flex items-center justify-center gap-2 rounded-md bg-basalt px-4 py-2 font-medium text-paper hover:bg-basalt-2 disabled:cursor-not-allowed disabled:opacity-50";
export const ghostButtonClass =
  "inline-flex items-center justify-center gap-2 rounded-md px-3 py-2 font-medium text-ink ring-1 ring-line hover:bg-white disabled:opacity-50";
export const inputClass =
  "w-full rounded-md border border-line bg-white px-3 py-2 text-ink placeholder:text-mute/70 focus:border-streak focus:outline-none";

export function ErrorNote({ children }: { children: ReactNode }) {
  if (!children) return null;
  return (
    <p role="alert" className="rounded-md bg-fail-soft px-3 py-2 text-sm text-fail">
      {children}
    </p>
  );
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="rounded-lg border border-dashed border-line bg-white/60 px-6 py-10 text-center">
      <p className="font-medium">{title}</p>
      {children ? <div className="mt-2 text-sm text-mute">{children}</div> : null}
    </div>
  );
}
