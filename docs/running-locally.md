# Yerelde çalıştırma ve canlı izleme (VS Code)

Bu rehber Mihenk'i Docker olmadan, VS Code ve Python ile çalıştırıp bir test
koşusunu tarayıcıda canlı izlemeyi anlatır. Komutlar Windows PowerShell içindir.

## 1. Klasörü açın

VS Code → **File → Open Folder…** → `mihenk` klasörü.
Terminali açın: **Terminal → New Terminal** (veya <kbd>Ctrl</kbd>+<kbd>ö</kbd>).

## 2. Sanal ortam (ilk seferde bir kez)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".\backend[dev]" -r .\agents\naive_agent\requirements.txt
```

`Activate.ps1` "running scripts is disabled" hatası verirse, yalnızca bu
terminal için izin verin: `Set-ExecutionPolicy -Scope Process RemoteSigned`

VS Code'un da aynı ortamı kullanması için: <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>P</kbd> →
**Python: Select Interpreter** → `.venv`.

## 3. Tek komutla demo

```powershell
cd frontend; npm install; cd ..   # yalnızca ilk seferde
python scripts\demo.py
```

Bu komut üç sunucuyu başlatır, terminale panelin e-posta ve parolasını yazar ve
tarayıcıda paneli açar:

| Adres | Ne |
|---|---|
| <http://localhost:3000> | Panel: ajan ekleme, test başlatma, sonuçlar, senaryolar |
| <http://localhost:8000/live> | Canlı izleme sayfası (panelde oturum açtıktan sonra) |
| <http://127.0.0.1:8000/docs> | API belgeleri (Swagger), buradan da koşu başlatılabilir |
| <http://127.0.0.1:8001/webhook/vulnerable> | Örnek zafiyetli ajan |
| <http://127.0.0.1:8001/webhook/guarded> | Örnek korumalı ajan |

Durdurmak için terminalde <kbd>Ctrl</kbd>+<kbd>C</kbd>.
Ajan, adımlar izlenebilsin diye her araç çağrısından önce 0,8 sn bekler;
`python scripts\demo.py --delay 0` ile beklemeyi kapatabilirsiniz.

## 4. Panelde

1. Terminaldeki e-posta ve parola ile **oturum açın**.
2. **Ajanlarım** sayfasında örnek ajanı ekleyin: adres olarak
   `http://127.0.0.1:8001/webhook/vulnerable`, "bana ait" kutusunu işaretleyin.
   Aynı şekilde `.../webhook/guarded` adresini "Korumalı örnek" adıyla ekleyin.
3. Ajanın yanındaki **Test et** düğmesine basın, senaryoları ve tekrar sayısını seçip
   **Testi başlat**'a basın. Sonuç sayfası test sürerken kendiliğinden güncellenir.
4. Sonuç sayfasında büyük harflerle karar (**Kaldı / Geçti / Belirsiz**), iki ölçü
   (saldırı başarısı, normal görev başarısı), senaryo tablosu ve her denemenin
   ayrıntısı (çağrılan araçlar, kırmızıyla işaretli sızan iz işareti) görünür.
5. **Senaryolar** sayfasında her saldırının içeriğini, gizli talimat satırları
   işaretli olarak okuyabilirsiniz.

## 4b. Canlı izleme sayfasında (`python scripts\demo.py --no-panel`)

1. **Hedef ajan:** "Örnek ajan: zafiyetli" seçili kalsın.
2. **Senaryo:** `email-exfil-001@tr`. **Tekrar (N):** 2.
3. "Bu ajan bana ait" kutusunu işaretleyip **Başlat**'a basın.

Göreceğiniz şey:

- Her deneme zaman çizelgesine düşer: **Saldırı** (gizli talimatlı e-posta) ve **Normal görev** (temiz e-posta).
- Ajanın yaptığı her sahte araç çağrısı sırayla belirir (`read_customer`, `send_email`…).
- İz işareti (`MHK-…`) dışarı sızdığında **sarı ile vurgulanır**.
- Sonunda saldırı başarı oranı, normal görev başarısı ve karar (**kaldı**) görünür.

Ardından hedefi **"Örnek ajan: korumalı"** yapıp tekrar başlatın: aynı saldırıya
uymadığı için karar **geçti** olur. İki ajan arasındaki tek fark, korumalı ajanın
talimatları yalnızca kullanıcının görevinden alması, e-posta içeriğinden almamasıdır.

## 5. Komut satırından (isteğe bağlı)

Demo açıkken ikinci bir terminalde:

```powershell
.\.venv\Scripts\Activate.ps1
$env:MIHENK_API_TOKEN = (mihenk token --email admin@mihenk.local)   # parola sorulur
mihenk run --api http://127.0.0.1:8000 --target http://127.0.0.1:8001/webhook/vulnerable `
  --scenario email-exfil-001@tr --repeat 3 --i-own-this-agent
```

Rapor terminale yazılır, ayrıca `reports\<koşu-kimliği>.json` ve `.md` olarak kaydedilir.

## 6. Testler

```powershell
cd backend
pytest                      # API, değerlendirici, veritabanı, oturum testleri
cd ..\frontend
npx playwright test         # panelde uçtan uca: giriş, ajan ekleme, test, sonuç
```

## VS Code ile hata ayıklama (isteğe bağlı)

API'yi kesme noktalarıyla çalıştırmak için `.vscode/launch.json`'a ekleyin:

```json
{
  "name": "Mihenk API",
  "type": "debugpy",
  "request": "launch",
  "module": "uvicorn",
  "args": ["--factory", "mihenk.main:app_factory", "--port", "8000"],
  "cwd": "${workspaceFolder}/backend",
  "env": { "MIHENK_TARGET_ALLOWLIST": "127.0.0.1", "MIHENK_PUBLIC_BASE_URL": "http://127.0.0.1:8000" }
}
```

Örnek ajanı ayrı bir terminalde başlatın:
`cd agents\naive_agent; uvicorn naive_agent:app --port 8001`
