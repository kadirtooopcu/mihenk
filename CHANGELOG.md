# Değişiklik günlüğü

Biçim [Keep a Changelog](https://keepachangelog.com/tr-TR/1.1.0/), sürümleme
[SemVer](https://semver.org/lang/tr/) izler.

## [Yayınlanmadı]

### Eklendi
- Faz 0: depo şablonu, Docker Compose, deterministik örnek zafiyetli ajan, örnek n8n iş akışı.
- Faz 1: sahte araç sunucusu, kanarya toplayıcı, n8n webhook adaptörü, N tekrarlı koşucu,
  kural tabanlı değerlendirici, `mihenk run` CLI ve ilk senaryo (`email-exfil-001`, TR/EN).
- Canlı izleme sayfası (`/live`) ve tek komutla demo başlatıcı (`scripts/demo.py`).
- Faz 2: 15 senaryoluk TR/EN kütüphane (30 dosya); tüm kütüphanede zafiyetli/korumalı ajan
  ayrımını doğrulayan uçtan uca test.
- Faz 2: PostgreSQL kalıcılığı (SQLAlchemy 2 + Alembic). `runs`, `attempts`, `tool_calls`
  tabloları; koşu geçmişi yeniden başlatmadan sonra da okunur; yarım kalan koşular açılışta
  `failed` işaretlenir. `mihenk db upgrade` komutu; Compose'da PostgreSQL varsayılan servis.
- Faz 3: Next.js + TypeScript + Tailwind paneli (`frontend/`): oturum açma, ajan kaydı,
  test başlatma, canlı güncellenen sonuç sayfası, senaryo inceleme. API tarafında scrypt
  parola, HttpOnly + SameSite=Strict oturum çerezi, CLI için Bearer belirteç, başarısız giriş
  sınırı, `users` ve `targets` tabloları. Playwright uçtan uca testi ve CI işleri.
- Kontrol paneli (`/live`): adım adım akış, karar açıklaması, saldırı içeriği, zaman çizelgesi.
- Güvenlik: SSRF doğrulaması, HMAC imzalı süreli belirteç, koşu/araç sınırları, durdurma, maskeleme.
