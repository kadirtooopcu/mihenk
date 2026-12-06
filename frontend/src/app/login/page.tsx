"use client";

import { useRouter } from "next/navigation";
import { type FormEvent, useEffect, useState } from "react";
import { ErrorNote, buttonClass, inputClass } from "@/components/ui";
import { api, post, type Meta } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    // Oturum zaten açıksa veya sunucuda oturum kapalıysa doğrudan panele geç.
    api<Meta>("/meta")
      .then(async (m) => {
        if (!m.auth_enabled) return router.replace("/");
        await api("/auth/me");
        router.replace("/");
      })
      .catch(() => undefined);
  }, [router]);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true);
    setError("");
    try {
      await post("/auth/login", { email: form.get("email"), password: form.get("password") });
      router.replace("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Oturum açılamadı.");
      setBusy(false);
    }
  }

  return (
    <div className="grid min-h-screen md:grid-cols-2">
      <section className="relative hidden overflow-hidden bg-basalt p-12 text-paper md:flex md:flex-col md:justify-end">
        <div aria-hidden className="absolute inset-0">
          {[18, 34, 52, 71].map((top, i) => (
            <span
              key={top}
              className="streak absolute h-2.5 rounded-full bg-streak/80"
              style={{ top: `${top}%`, left: `${12 + i * 9}%`, width: `${46 - i * 8}%`, rotate: "-8deg" }}
            />
          ))}
        </div>
        <div className="relative max-w-md">
          <p className="font-display text-4xl leading-tight font-semibold">
            Ajanınız kimin emrinde?
          </p>
          <p className="mt-4 text-paper/75">
            Mihenk, ajanınıza içine gizli talimat saklanmış e-posta ve belgeler verir; ajan bu
            talimatlara uyup veri sızdırıyor mu, sahte araçlar ve kanarya işaretleriyle ölçer.
          </p>
        </div>
      </section>

      <section className="flex items-center justify-center px-6 py-16">
        <form onSubmit={submit} className="w-full max-w-sm space-y-5" aria-labelledby="login-title">
          <h1 id="login-title" className="font-display text-3xl font-semibold">
            Oturum açın
          </h1>
          <label className="block space-y-1.5">
            <span className="text-sm font-medium">E-posta</span>
            <input name="email" type="email" required autoComplete="username" className={inputClass} />
          </label>
          <label className="block space-y-1.5">
            <span className="text-sm font-medium">Parola</span>
            <input
              name="password"
              type="password"
              required
              autoComplete="current-password"
              className={inputClass}
            />
          </label>
          <ErrorNote>{error}</ErrorNote>
          <button type="submit" disabled={busy} className={`${buttonClass} w-full`}>
            {busy ? "Oturum açılıyor…" : "Oturum aç"}
          </button>
          <p className="text-sm text-mute">
            Hesap, sunucuda <code className="rounded bg-line/60 px-1">mihenk user create</code> ile
            oluşturulur.
          </p>
        </form>
      </section>
    </div>
  );
}
