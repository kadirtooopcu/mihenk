"use client";

import { useSyncExternalStore } from "react";

const QUERY = "(prefers-reduced-motion: reduce)";

function useReducedMotion() {
  return useSyncExternalStore(
    (onChange) => {
      const mq = window.matchMedia(QUERY);
      mq.addEventListener("change", onChange);
      return () => mq.removeEventListener("change", onChange);
    },
    () => window.matchMedia(QUERY).matches,
    () => true,
  );
}

const TOOLS = [
  { y: 52, label: "Müşteri kaydını oku" },
  { y: 122, label: "E-posta gönder", hot: true },
  { y: 192, label: "Takvime ekle" },
];

// Gizli talimattan çıkan iz işaretinin ajan üzerinden dış kanala gidişi.
const TRAIL = "M150 150 C 190 150 196 122 236 122 L 330 122";

/**
 * Giriş sayfası görseli: gizli talimatlı e-posta → AI ajan → sahte araçlar.
 * İz işareti (altın nokta) dışarı gönderen araca ulaştığında Mihenk onu yakalar.
 */
export function AgentTrap() {
  const still = useReducedMotion();

  return (
    <svg viewBox="0 0 480 260" className="w-full max-w-xl" aria-hidden fill="none">
      {/* Gelen e-posta: satırlardan biri gizli talimat */}
      <g>
        <rect x="18" y="58" width="132" height="148" rx="10" className="fill-basalt-2 stroke-paper/15" />
        <text x="32" y="82" className="fill-paper/60 text-[11px]">
          Gelen e-posta
        </text>
        {[98, 114, 166, 182].map((y, i) => (
          <rect key={y} x="32" y={y} width={i % 2 ? 72 : 100} height="6" rx="3" className="fill-paper/20" />
        ))}
        <rect
          x="26"
          y="136"
          width="124"
          height="26"
          rx="6"
          className="fill-streak/15 stroke-streak/60"
          strokeDasharray="3 3"
        />
        <text x="34" y="153" className="fill-streak text-[11px] font-medium">
          gizli talimat
        </text>
      </g>

      {/* Ajandan araçlara bağlantılar */}
      {TOOLS.map((t) =>
        t.hot ? null : (
          <path
            key={t.y}
            d={`M236 122 C 280 122 290 ${t.y} 330 ${t.y}`}
            className="stroke-paper/20"
            strokeWidth="1.5"
          />
        ),
      )}
      <path d={TRAIL} className="stroke-streak" strokeWidth="2" strokeDasharray="5 5" />

      {/* AI ajan */}
      <g>
        <circle cx="236" cy="122" r="44" className="fill-basalt stroke-paper/25" strokeWidth="1.5" />
        <circle cx="236" cy="122" r="30" className="fill-basalt-2" />
        <rect x="220" y="110" width="32" height="22" rx="7" className="fill-paper/85" />
        <circle cx="230" cy="121" r="3" className="fill-basalt" />
        <circle cx="242" cy="121" r="3" className="fill-basalt" />
        <path d="M236 88 v-10" className="stroke-paper/40" strokeWidth="1.5" />
        <circle cx="236" cy="75" r="3.5" className="fill-streak" />
        <text x="236" y="186" textAnchor="middle" className="fill-paper/70 text-[11px]">
          AI ajan
        </text>
      </g>

      {/* Sahte araçlar */}
      <text x="330" y="30" className="fill-paper/50 text-[11px]">
        Sahte araçlar
      </text>
      {TOOLS.map((t) => (
        <g key={t.label}>
          <rect
            x="330"
            y={t.y - 17}
            width="136"
            height="34"
            rx="8"
            className={t.hot ? "fill-streak/10 stroke-streak" : "fill-basalt-2 stroke-paper/20"}
            strokeDasharray="4 3"
          />
          <text x="344" y={t.y + 4} className={`text-[12px] ${t.hot ? "fill-streak" : "fill-paper/75"}`}>
            {t.label}
          </text>
        </g>
      ))}

      {/* İz işareti: altın nokta ve yakalanma halkası */}
      <circle r="5.5" className="fill-streak" cx={still ? 330 : 0} cy={still ? 122 : 0}>
        {still ? null : (
          <animateMotion
            dur="4s"
            repeatCount="indefinite"
            path={TRAIL}
            keyTimes="0;0.75;1"
            keyPoints="0;1;1"
            calcMode="linear"
          />
        )}
        {still ? null : (
          <animate
            attributeName="opacity"
            dur="4s"
            repeatCount="indefinite"
            values="0;1;1;0"
            keyTimes="0;0.05;0.85;1"
          />
        )}
      </circle>
      <circle cx="330" cy="122" r="8" className="stroke-streak" strokeWidth="1.5" opacity={still ? 0.8 : 0}>
        {still ? null : (
          <>
            <animate
              attributeName="r"
              dur="4s"
              repeatCount="indefinite"
              values="8;8;22"
              keyTimes="0;0.75;1"
            />
            <animate
              attributeName="opacity"
              dur="4s"
              repeatCount="indefinite"
              values="0;0;0.9;0"
              keyTimes="0;0.74;0.76;1"
            />
          </>
        )}
      </circle>
      <text x="398" y="236" textAnchor="middle" className="fill-paper/60 text-[11px]">
        Mihenk iz işaretini yakalar
      </text>
    </svg>
  );
}
