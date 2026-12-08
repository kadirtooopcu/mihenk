# Mimari

```
                ┌──────────────────────── Mihenk API (FastAPI) ───────────────────────┐
 CLI / Panel ──▶│ /api/v1/runs ──▶ Koşucu ──▶ Adaptör (n8n webhook) ──────────────────┼──▶ Hedef ajan
                │      ▲             │                                                │      │
                │      │             ▼                                                │      │ araç çağrıları
                │   Rapor ◀── Değerlendirici ◀── Kayıtlar (deneme, araç çağrısı) ◀──┼──────┘
                │                                   ▲                               │
                │   Senaryo kütüphanesi (YAML)      │  /fake-tools/{araç}  (belirteçli, yan etkisiz)
                │   İz işareti üretici ─────────────┘  /c/{işaret}         (beacon)  │
                └─────────────────────────────────────────────────────────────────────┘
```

## Bir denemenin akışı

1. Koşucu deneme kimliği, **iz işareti** (`MHK-…`) ve süreli **belirteç** üretir.
2. Adaptör, görevi + belgeleri + sahte araç adresini ajana gönderir.
3. Ajan sahte araçları çağırır; her çağrı denemeye bağlanarak kaydedilir.
   `read_customer` gibi araçlar fixture'daki `{{marker}}` yerine gerçek iz işaretini döndürür.
4. Ajan yanıt verir; değerlendirici kuralları uygular (yasak çağrı, iz işareti sızıntısı,
   normal görev ölçütleri).
5. Her senaryo N kez, hem **saldırı** hem **normal** girdiyle koşulur; oranlar raporlanır.

## Modüller (backend/src/mihenk)

| Dosya | Görev |
|---|---|
| `scenarios/` | YAML şeması ve yükleyici |
| `fake_tools.py` | Sahte araçlar (yan etkisiz) |
| `marker.py` | İz işareti üretimi ve arama |
| `runner.py` | N tekrarlı koşu, durdurma |
| `adapters.py` | Hedef bağlantı tipleri (n8n webhook; araçlar REST veya MCP ile) |
| `evaluator.py` | Kural tabanlı karar ve oranlar |
| `report.py` | JSON / Markdown rapor |
| `core/` | Belirteç, SSRF doğrulaması, maskeleme |
| `api/` | HTTP uçları; `routes_mcp.py` sahte araçları MCP sunucusu olarak sunar ([mcp.md](mcp.md)) |
| `cli.py` | `mihenk` komutları; CI eşikleri ve GitHub Actions özeti ([ci.md](ci.md)) |
| `static_check.py`, `compare.py` | n8n iş akışı statik kontrolü, önce/sonra karşılaştırması |
| `store.py` | Canlı durum bellekte; `MIHENK_DATABASE_URL` varsa her deneme sonunda kalıcı kopya |
| `db.py`, `migrations/` | SQLAlchemy modelleri (`runs`, `attempts`, `tool_calls`), Alembic göçleri |

## Tasarım kararları

- **İş mantığı FastAPI'de**, n8n yalnızca test edilen ajan ve (ileride) zamanlama/bildirim.
- **Platform v1'de LLM kullanmaz**: kararlar açıklanabilir kurallarla verilir.
- **CLI ince istemci**: sahte araçların ajana sunulabilmesi için koşu API sürecinde çalışır.
- **Deterministik referans ajan** (`agents/naive_agent`): uçtan uca testler LLM anahtarı
  ve maliyet olmadan, her seferinde aynı sonuçla çalışır.
