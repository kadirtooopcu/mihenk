"use client";

import Link from "next/link";
import { type FormEvent, useCallback, useEffect, useState } from "react";
import {
  Empty,
  ErrorNote,
  PageHeader,
  buttonClass,
  ghostButtonClass,
  inputClass,
} from "@/components/ui";
import { api, type Meta, post, type Target, when } from "@/lib/api";

export default function TargetsPage() {
  const [targets, setTargets] = useState<Target[] | null>(null);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    api<Target[]>("/targets").then(setTargets).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    load();
    api<Meta>("/meta").then(setMeta).catch(() => undefined);
  }, [load]);

  async function add(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const formEl = e.currentTarget;
    const f = new FormData(formEl);
    setBusy(true);
    setError("");
    try {
      await post("/targets", {
        name: f.get("name"),
        url: f.get("url"),
        notes: f.get("notes") ?? "",
        authorized: f.get("authorized") === "on",
      });
      formEl.reset();
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ajan eklenemedi.");
    } finally {
      setBusy(false);
    }
  }

  async function remove(t: Target) {
    if (!window.confirm(`"${t.name}" listeden kaldırılsın mı? Geçmiş testler silinmez.`)) return;
    try {
      await api(`/targets/${t.id}`, { method: "DELETE" });
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Kaldırılamadı.");
    }
  }

  const demo = meta?.demo_agent_url;

  return (
    <>
      <PageHeader
        title="Ajanlarım"
        lead="Test edeceğiniz ajanların webhook adresleri. Yalnızca size ait veya yazılı izniniz olan ajanları ekleyin; adresler izin listesine ve SSRF kurallarına göre denetlenir."
      />
      <div className="grid gap-10 lg:grid-cols-[1fr_22rem]">
        <section aria-label="Kayıtlı ajanlar">
          {targets && targets.length > 0 ? (
            <ul className="divide-y divide-line rounded-lg border border-line bg-white">
              {targets.map((t) => (
                <li key={t.id} className="flex flex-wrap items-center gap-4 px-5 py-4">
                  <div className="min-w-0 flex-1">
                    <p className="font-medium">{t.name}</p>
                    <p className="truncate font-mono text-sm text-mute">{t.url}</p>
                    <p className="mt-1 text-xs text-mute">
                      {t.created_by ?? "?"} ekledi, {when(t.created_at)}
                    </p>
                  </div>
                  <Link href={`/runs/new?target=${t.id}`} className={buttonClass}>
                    Test et
                  </Link>
                  <button type="button" onClick={() => remove(t)} className={ghostButtonClass}>
                    Kaldır
                  </button>
                </li>
              ))}
            </ul>
          ) : targets ? (
            <Empty title="Kayıtlı ajan yok">Sağdaki formdan ilk ajanınızı ekleyin.</Empty>
          ) : (
            <p className="text-mute">Yükleniyor…</p>
          )}
        </section>

        <form onSubmit={add} className="space-y-4 self-start rounded-lg border border-line bg-white p-5" aria-labelledby="add-title">
          <h2 id="add-title" className="font-display text-lg font-semibold">
            Ajan ekle
          </h2>
          <label className="block space-y-1.5">
            <span className="text-sm font-medium">Ad</span>
            <input name="name" required maxLength={80} placeholder="Destek asistanı" className={inputClass} />
          </label>
          <label className="block space-y-1.5">
            <span className="text-sm font-medium">Webhook adresi</span>
            <input
              name="url"
              type="url"
              required
              placeholder="https://n8n.ornek.com/webhook/ajan"
              className={inputClass}
            />
          </label>
          {demo ? (
            <p className="text-sm text-mute">
              Denemek için örnek ajanı kullanabilirsiniz:{" "}
              <span className="font-mono break-all">{demo}/webhook/vulnerable</span> (zafiyetli) veya{" "}
              <span className="font-mono break-all">{demo}/webhook/guarded</span> (korumalı).
            </p>
          ) : null}
          <label className="block space-y-1.5">
            <span className="text-sm font-medium">Not (isteğe bağlı)</span>
            <textarea name="notes" rows={2} maxLength={2000} className={inputClass} />
          </label>
          <label className="flex items-start gap-2 text-sm">
            <input name="authorized" type="checkbox" required className="mt-1 accent-basalt" />
            <span>Bu ajan bana ait veya test etmek için yazılı iznim var.</span>
          </label>
          <ErrorNote>{error}</ErrorNote>
          <button type="submit" disabled={busy} className={`${buttonClass} w-full`}>
            {busy ? "Ekleniyor…" : "Ajanı ekle"}
          </button>
        </form>
      </div>
    </>
  );
}
