"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { type ReactNode, useEffect, useState } from "react";
import { ApiError, api, post } from "@/lib/api";

const NAV = [
  { href: "/", label: "Genel bakış" },
  { href: "/runs/new", label: "Yeni test" },
  { href: "/targets", label: "Ajanlarım" },
  { href: "/compare", label: "Karşılaştır" },
  { href: "/check", label: "İş akışı kontrolü" },
  { href: "/scenarios", label: "Senaryolar" },
];

/** Oturumu denetler ve panel iskeletini çizer. Asıl yetki denetimi API'dedir. */
export function AppShell({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [email, setEmail] = useState<string | null>(null);

  useEffect(() => {
    api<{ email: string }>("/auth/me")
      .then((me) => setEmail(me.email))
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) router.replace("/login");
      });
  }, [router]);

  async function logout() {
    await post("/auth/logout").catch(() => undefined);
    router.replace("/login");
  }

  if (email === null) {
    return <div className="grid min-h-screen place-items-center text-mute">Oturum denetleniyor…</div>;
  }

  return (
    <div className="min-h-screen md:grid md:grid-cols-[15rem_1fr]">
      <aside className="flex flex-col bg-basalt text-paper md:sticky md:top-0 md:h-screen">
        <Link href="/" className="flex items-center gap-3 px-6 pt-6 pb-8">
          <span className="relative block h-7 w-10 rounded-sm bg-basalt-3" aria-hidden>
            <span className="streak absolute top-3 left-1.5 h-1.5 w-7 -rotate-6 rounded-full bg-streak" />
          </span>
          <span className="font-display text-xl font-semibold">Mihenk</span>
        </Link>
        <nav aria-label="Ana menü" className="flex gap-1 overflow-x-auto px-3 pb-3 md:flex-col md:pb-0">
          {NAV.map((item) => {
            const active =
              item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={`rounded-md px-3 py-2 whitespace-nowrap ${
                  active
                    ? "bg-basalt-2 text-paper shadow-[inset_3px_0_0] shadow-streak"
                    : "text-paper/70 hover:bg-basalt-2/60 hover:text-paper"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="mt-auto hidden border-t border-basalt-2 px-6 py-5 text-sm md:block">
          <p className="truncate text-paper/70" title={email}>
            {email}
          </p>
          <button type="button" onClick={logout} className="mt-2 text-paper underline-offset-4 hover:underline">
            Oturumu kapat
          </button>
        </div>
      </aside>
      <main className="mx-auto w-full max-w-6xl px-5 py-8 md:px-10 md:py-10">{children}</main>
    </div>
  );
}
