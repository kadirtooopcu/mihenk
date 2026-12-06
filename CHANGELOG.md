# Değişiklik günlüğü

Biçim [Keep a Changelog](https://keepachangelog.com/tr-TR/1.1.0/), sürümleme
[SemVer](https://semver.org/lang/tr/) izler.

## [Yayınlanmadı]

### Değişti
- Terim: "kanarya" yerine **iz işareti** (EN: *trace marker*). Kodda `marker`, senaryolarda
  `{{marker}}` ve `marker_must_not_leak`, kural adı `marker_leak`; `attempts` sütunları 0003 göçüyle
  yeniden adlandırıldı (mevcut veri korunur).
- Giriş sayfası: AI ajanın gizli talimatla sahte araca veri sızdırmasını anlatan görsel.

### Eklendi
- Faz 0: depo şablonu, Docker Compose, deterministik örnek zafiyetli ajan, örnek n8n iş akışı.
- Faz 1: sahte araç sunucusu, iz işareti toplayıcı, n8n webhook adaptörü, N tekrarlı koşucu,
  kural tabanlı değerlendirici, `mihenk run` CLI ve ilk senaryo (`email-exfil-001`, TR/EN).
- Canlı izleme sayfası (`/live`) ve tek komutla demo başlatıcı (`scripts/demo.py`).
- Faz 2: 15 senaryoluk TR/EN kütüphane (30 dosya); tüm kütüphanede zafiyetli/korumalı ajan
  ayrımını doğrulayan uçtan uca test.
- Faz 2: PostgreSQL kalıcılığı (SQLAlchemy 2 + Alembic). `runs`, `attempts`, `tool_calls`
  tabloları; koşu geçmişi yeniden başlatmadan sonra da okunur; yarım kalan koşular açılışta
  `failed` işaretlenir. `mihenk db upgrade` komutu; Compose'da PostgreSQL varsayılan servis.
- Faz 4: önce/sonra karşılaştırması (`GET /api/v1/compare`, `mihenk compare`, panelde
  Karşılaştır sayfası): saldırı ve normal görev başarısındaki değişim, önlemin ajanın işini
  bozduğuna dair uyarı. n8n iş akışı statik kontrolü (`POST /api/v1/static-check`,
  `mihenk check`, panelde İş akışı kontrolü sayfası): ölümcül üçlü, modelin seçtiği alıcı,
  silme aracı, korumasız webhook, sabit anahtar, kod aracı gibi kurallar (MHK-S01…S08).
- Faz 3: Next.js + TypeScript + Tailwind paneli (`frontend/`): oturum açma, ajan kaydı,
  test başlatma, canlı güncellenen sonuç sayfası, senaryo inceleme. API tarafında scrypt
  parola, HttpOnly + SameSite=Strict oturum çerezi, CLI için Bearer belirteç, başarısız giriş
  sınırı, `users` ve `targets` tabloları. Playwright uçtan uca testi ve CI işleri.
- Kontrol paneli (`/live`): adım adım akış, karar açıklaması, saldırı içeriği, zaman çizelgesi.
- Güvenlik: SSRF doğrulaması, HMAC imzalı süreli belirteç, koşu/araç sınırları, durdurma, maskeleme.
