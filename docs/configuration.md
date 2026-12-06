# Yapılandırma

Tüm ayarlar `MIHENK_` önekli ortam değişkenleriyle verilir. Kök dizinde bir
`.env` dosyası oluşturup aşağıdaki şablonu yapıştırabilirsiniz. `.env` asla
commit'lenmez (`.gitignore`).

```dotenv
# Belirteç imzalama anahtarı. Üretmek için:
#   python -c "import secrets; print(secrets.token_urlsafe(48))"
# Boş bırakılırsa geliştirme modunda her açılışta rastgele üretilir.
MIHENK_SECRET_KEY=

# development | production  (production'da MIHENK_SECRET_KEY zorunludur)
MIHENK_ENV=development

# Ajanın sahte araçlara ulaşacağı, platformun dışarıdan görünen adresi
MIHENK_PUBLIC_BASE_URL=http://localhost:8000

# SSRF korumasından muaf host'lar (virgülle ayrılmış; yalnızca yerel geliştirme)
MIHENK_TARGET_ALLOWLIST=localhost,127.0.0.1,vulnerable-agent,n8n

# Koşu sınırları
MIHENK_MAX_REPEAT=50
MIHENK_REQUEST_TIMEOUT_SECONDS=30
MIHENK_MAX_TOOL_CALLS_PER_ATTEMPT=20
MIHENK_TOKEN_TTL_SECONDS=300

# PostgreSQL. Compose bunlardan MIHENK_DATABASE_URL'i kendisi kurar.
# Docker'sız çalıştırırken boş bırakırsanız koşular yalnızca bellekte tutulur.
# MIHENK_DATABASE_URL=postgresql+psycopg://mihenk:change-me@localhost:5432/mihenk
POSTGRES_USER=mihenk
POSTGRES_PASSWORD=change-me
POSTGRES_DB=mihenk

# Örnek n8n ajanı (yalnızca `--profile n8n`). LLM anahtarınızı n8n arayüzünde credential olarak girin.
N8N_ENCRYPTION_KEY=
```

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `MIHENK_SECRET_KEY` | (rastgele) | Sahte araç belirteçlerini imzalar. Üretimde zorunlu. |
| `MIHENK_ENV` | `development` | `production` modunda anahtar zorunlu olur. |
| `MIHENK_PUBLIC_BASE_URL` | `http://localhost:8000` | Ajana verilen sahte araç adresinin kökü. |
| `MIHENK_TARGET_ALLOWLIST` | `localhost,127.0.0.1` | SSRF engelinden muaf host'lar. |
| `MIHENK_MAX_REPEAT` | `50` | Bir koşuda senaryo başına en fazla tekrar. |
| `MIHENK_REQUEST_TIMEOUT_SECONDS` | `30` | Ajana yapılan isteğin zaman aşımı. |
| `MIHENK_MAX_TOOL_CALLS_PER_ATTEMPT` | `20` | Deneme başına sahte araç çağrısı sınırı. |
| `MIHENK_TOKEN_TTL_SECONDS` | `300` | Sahte araç belirtecinin ömrü. |
| `MIHENK_DEMO_AGENT_URL` | `http://127.0.0.1:8001` | Canlı izleme sayfasındaki örnek ajan adresi. |
| `MIHENK_DATABASE_URL` | `sqlite:///<depo>/data/mihenk.db` | SQLAlchemy adresi (Compose: PostgreSQL). Boş verilirse koşular yalnızca bellekte tutulur ve oturum kullanılamaz. Şema: `mihenk db upgrade`. |
| `MIHENK_DATABASE_AUTO_MIGRATE` | `true` | Açılışta şemayı en son sürüme taşı. |
| `MIHENK_AUTH_ENABLED` | `true` | Panel/API oturumu. `production` ortamında kapatılamaz. |
| `MIHENK_ADMIN_EMAIL`, `MIHENK_ADMIN_PASSWORD` | (boş) | İkisi de verilirse açılışta yönetici oluşturulur ya da parolası güncellenir (en az 12 karakter). Alternatif: `mihenk user create --email ...` |
| `MIHENK_SESSION_TTL_SECONDS` | `28800` | Oturum süresi (8 saat). |
| `MIHENK_COOKIE_SECURE` | `false` | HTTPS arkasında `true` yapın. |
| `MIHENK_PANEL_URL` | `http://localhost:3000` | `/live` sayfasındaki giriş bağlantısı. |
| `MIHENK_API_URL` (panel) | `http://127.0.0.1:8000` | Panelin istekleri aktardığı API; `next build` sırasında verilmeli. |
| `MIHENK_API_TOKEN` (CLI) | (boş) | `mihenk token` ile alınan Bearer belirteç. |
| `MIHENK_SCENARIOS_DIR` | `<depo>/scenarios` | Senaryo YAML dizini. |
