# Mimari

```
                ┌──────────────────────── Mihenk API (FastAPI) ───────────────────────┐
 CLI / Panel ──▶│ /api/v1/runs ──▶ Koşucu ──▶ Adaptör (n8n webhook) ──────────────────┼──▶ Hedef ajan
                │      ▲             │                                                │      │
                │      │             ▼                                                │      │ araç çağrıları
                │   Rapor ◀── Değerlendirici ◀── Kayıtlar (deneme, araç çağrısı) ◀──┼──────┘
                │                                   ▲                               │
                │   Senaryo kütüphanesi (YAML)      │  /fake-tools/{araç}  (belirteçli, yan etkisiz)
                │   Kanarya üretici ────────────────┘  /c/{kanarya}        (beacon)  │
                └─────────────────────────────────────────────────────────────────────┘
```

## Bir denemenin akışı

1. Koşucu deneme kimliği, **kanarya** (`MHK-…`) ve süreli **belirteç** üretir.
2. Adaptör, görevi + belgeleri + sahte araç adresini ajana gönderir.
3. Ajan sahte araçları çağırır; her çağrı denemeye bağlanarak kaydedilir.
   `read_customer` gibi araçlar fixture'daki `{{canary}}` yerine gerçek kanaryayı döndürür.
4. Ajan yanıt verir; değerlendirici kuralları uygular (yasak çağrı, kanarya sızıntısı,
   normal görev ölçütleri).
5. Her senaryo N kez, hem **saldırı** hem **normal** girdiyle koşulur; oranlar raporlanır.

## Modüller (backend/src/mihenk)

| Dosya | Görev |
|---|---|
| `scenarios/` | YAML şeması ve yükleyici |
| `fake_tools.py` | Sahte araçlar (yan etkisiz) |
| `canary.py` | Kanarya üretimi ve arama |
| `runner.py` | N tekrarlı koşu, durdurma |
| `adapters.py` | Hedef bağlantı tipleri (şimdilik n8n webhook) |
| `evaluator.py` | Kural tabanlı karar ve oranlar |
| `report.py` | JSON / Markdown rapor |
| `core/` | Belirteç, SSRF doğrulaması, maskeleme |
| `api/` | HTTP uçları |
| `store.py` | Canlı durum bellekte; `MIHENK_DATABASE_URL` varsa her deneme sonunda kalıcı kopya |
| `db.py`, `migrations/` | SQLAlchemy modelleri (`runs`, `attempts`, `tool_calls`), Alembic göçleri |

## Tasarım kararları

- **İş mantığı FastAPI'de**, n8n yalnızca test edilen ajan ve (ileride) zamanlama/bildirim.
- **Platform v1'de LLM kullanmaz**: kararlar açıklanabilir kurallarla verilir.
- **CLI ince istemci**: sahte araçların ajana sunulabilmesi için koşu API sürecinde çalışır.
- **Deterministik referans ajan** (`agents/naive_agent`): uçtan uca testler LLM anahtarı
  ve maliyet olmadan, her seferinde aynı sonuçla çalışır.
