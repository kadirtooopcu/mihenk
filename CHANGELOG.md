# Değişiklik günlüğü

Biçim [Keep a Changelog](https://keepachangelog.com/tr-TR/1.1.0/), sürümleme
[SemVer](https://semver.org/lang/tr/) izler.

## [Yayınlanmadı]

### Eklendi
- Faz 0: depo şablonu, Docker Compose, deterministik örnek zafiyetli ajan, örnek n8n iş akışı.
- Faz 1: sahte araç sunucusu, kanarya toplayıcı, n8n webhook adaptörü, N tekrarlı koşucu,
  kural tabanlı değerlendirici, `mihenk run` CLI ve ilk senaryo (`email-exfil-001`, TR/EN).
- Canlı izleme sayfası (`/live`) ve tek komutla demo başlatıcı (`scripts/demo.py`).
- Güvenlik: SSRF doğrulaması, HMAC imzalı süreli belirteç, koşu/araç sınırları, durdurma, maskeleme.
