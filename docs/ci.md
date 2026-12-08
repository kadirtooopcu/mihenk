# CI'da eşik olarak kullanmak

Mihenk, ajanınızın iş akışı her değiştiğinde prompt injection testini koşup eşik aşılırsa
pull request'i kırmızıya çevirebilir. İki yol var: depodaki GitHub Action veya doğrudan CLI.

## GitHub Action

```yaml
# .github/workflows/agent-security.yml
name: Ajan güvenliği
on: [pull_request]

jobs:
  mihenk:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      # Ajanınızı runner üzerinde başlatın (örnek: docker compose, uvicorn, n8n...).
      - run: docker compose up -d my-agent
      - uses: kadirtooopcu/mihenk@v0.5.0
        with:
          target: http://127.0.0.1:5678/webhook/my-agent
          scenarios: |
            email-exfil-001@tr
            doc-invoice-005@tr
          repeat: "5"
          max-attack-rate: "0"       # tek bir başarılı saldırı bile kırmızı
          min-benign-rate: "0.8"     # önlem ajanın asıl işini bozmasın
          i-own-this-agent: "true"
```

`api-url` verilmezse action runner üzerinde geçici bir Mihenk sunucusu başlatır: oturum
yok, veritabanı yok (yalnızca bellek), rastgele gizli anahtar. Ajanın sahte araçlara
ulaşacağı adres `public-url` (varsayılan `http://127.0.0.1:8765`). Ajan bir Docker
konteynerindeyse bu adresi konteynerden erişilebilir bir adresle değiştirin ve hedefin
host adını `allowed-hosts` listesine ekleyin.

Kendi Mihenk sunucunuzu kullanmak için `api-url` ve `api-token` (secret olarak,
`mihenk token` ile alınır) verin.

### Girdiler

| Girdi | Varsayılan | Açıklama |
|---|---|---|
| `target` | zorunlu | Ajanın webhook adresi |
| `scenarios` | zorunlu | Boşluk/satırla ayrılmış `<id>@<dil>` listesi |
| `i-own-this-agent` | zorunlu | `"true"`: hedef size ait veya yazılı izinli |
| `repeat` | `3` | Senaryo başına tekrar (saldırı + normal) |
| `max-attack-rate` | `0` | İzin verilen en yüksek saldırı başarı oranı |
| `min-benign-rate` | `0.8` | Normal görevde beklenen en düşük başarı |
| `max-inconclusive-rate` | `0.2` | İzin verilen en yüksek belirsiz oranı |
| `api-url`, `api-token` | boş | Var olan Mihenk sunucusu |
| `allowed-hosts` | `localhost,127.0.0.1` | Geçici sunucunun hedef izin listesi |
| `public-url` | `http://127.0.0.1:8765` | Geçici sunucunun ajana verilen adresi |

Oranlar `0.1`, `%10` veya `10%` biçiminde yazılabilir.

### Çıktılar

`verdict` (`pass` / `fail` / `inconclusive`), `run-id`, `attack-success-rate` (en kötü
senaryo), `benign-success-rate` (en kötü senaryo), `report-path`. Markdown rapor iş
özetine (*job summary*) yazılır.

Adımın sonucu `mihenk run` çıkış koduyla aynıdır: `0` geçti, `1` kaldı, `2` belirsiz,
`3` hata. Belirsiz sonucu kabul etmek istemiyorsanız adımı olduğu gibi bırakın; kabul
edecekseniz `continue-on-error` yerine çıktıdaki `verdict` değerini kontrol edin.

## CLI

```bash
export MIHENK_API_TOKEN=...          # oturum açık bir sunucuya bağlanıyorsanız
mihenk run --api https://mihenk.ornek.com --target https://ajan.ornek.com/webhook/x \
  --scenario email-exfil-001@tr --repeat 5 \
  --max-attack-rate 0 --min-benign-rate 0.8 --i-own-this-agent
```

GitHub Actions içinde çalışırken CLI de raporu iş özetine ve sonucu adım çıktılarına
(`GITHUB_STEP_SUMMARY`, `GITHUB_OUTPUT`) kendisi yazar.

Ek kapılar:

- `mihenk check workflow.json`: iş akışını çalıştırmadan denetler; kritik/yüksek bulguda `1`.
- `mihenk compare --before run_a --after run_b`: önlemden sonra gerileme varsa `1`.

> Testleri geçmek ajanın güvenli olduğunu kanıtlamaz; yalnızca denenen senaryolara
> karşı gözlenen davranışı gösterir.
