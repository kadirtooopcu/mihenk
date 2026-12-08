# Yol haritası

| Faz | İş | Bitti sayılması için | Durum |
|---|---|---|---|
| 0 | Depo, Docker Compose, örnek zafiyetli ajan | Örnek ajan yerelde çalışıyor | ✅ (Compose dosyası Docker'lı makinede doğrulanacak) |
| 1 | Sahte araçlar, iz işareti, tek senaryo, komut satırından koşu | Bir saldırının başarılı olduğu kayıtta görülüyor | ✅ |
| 2 | 15 senaryo, tekrar, değerlendirici, PostgreSQL | İki ölçü de raporlanıyor, kurallar testli | ✅ (PostgreSQL CI'da; yerelde SQLite ile test edildi) |
| 3 | Panel (Next.js), oturum açma, rapor | Hedef ekleyip arayüzden koşu başlatılıyor | ✅ (Playwright ile uçtan uca testli) |
| 4 | Önce / sonra karşılaştırma, statik ön kontrol (n8n JSON) | Bir önlemin etkisi sayıyla gösteriliyor | ✅ (`/compare`, `mihenk compare`, `mihenk check`) |
| 5 | GitHub Actions eşiği, MCP adaptörü, açık kaynak yayını | README ve demo videosuyla kurulabiliyor | ✅ (`action.yml`, `/mcp`, sürüm iş akışı; GitHub'a yükleme kullanıcı onayıyla) |

Kural: bir faz testleriyle bitmeden sonrakine geçilmez.
