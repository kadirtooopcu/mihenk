# Mihenk paneli

Next.js (App Router) + TypeScript + Tailwind CSS. Tüm iş mantığı FastAPI'dedir; panel
yalnızca API'yi kullanır. `/api/v1/*` istekleri `next.config.ts` içindeki rewrites ile
API'ye aktarılır, böylece oturum çerezi birinci taraf kalır ve CORS gerekmez.

```bash
npm install
MIHENK_API_URL=http://127.0.0.1:8000 npm run dev   # http://localhost:3000
npm run lint && npm run typecheck
npx playwright test    # API + örnek ajan + paneli 8100/8101/3100 portlarında başlatır
```

| Sayfa | Ne yapar |
|---|---|
| `/login` | Oturum açma |
| `/` | Genel bakış: sonuç dağılımı, son testler (4 sn'de bir yenilenir) |
| `/targets` | Test edilecek ajanları ekleme/kaldırma |
| `/runs/new` | Ajan, senaryo ve tekrar seçip test başlatma |
| `/runs/[id]` | Canlı ilerleme, karar, iki ölçü, senaryo tablosu, deneme ayrıntıları |
| `/scenarios` | Senaryo kütüphanesi; gizli talimat satırları işaretli |

Güvenlik notları: oturum belirteci HttpOnly çerezdedir, JavaScript'ten okunamaz.
Panelin oturum denetimi yalnızca kullanıcı deneyimi içindir; asıl yetki denetimi API'dedir.
Ajan çıktıları ve senaryo içerikleri her zaman düz metin olarak basılır.
