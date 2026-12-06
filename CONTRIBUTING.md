# Katkı Rehberi

Katkılarınız için teşekkürler! Bu belge geliştirme akışını özetler.

## Geliştirme ortamı

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
```

Tüm yığını Docker ile çalıştırmak için kök dizinde `docker compose up --build`.

## Dal (branch) modeli

- `main` her zaman çalışır ve testleri geçer durumda tutulur.
- Her iş kendi dalında yapılır: `feat/<konu>`, `fix/<konu>`, `docs/<konu>`, `chore/<konu>`.
- Değişiklikler pull request ile `main`'e alınır; CI yeşil olmadan birleştirilmez.

## Commit mesajları

[Conventional Commits](https://www.conventionalcommits.org/) kullanılır:

```
feat(runner): N tekrarlı koşu desteği
fix(ssrf): IPv6 link-local adresleri engelle
docs: senaryo formatını açıkla
test(evaluator): iz işareti sızıntısı kuralı
```

## Yeni senaryo eklemek

1. `scenarios/<dil>/` altına YAML dosyası ekleyin (format: [docs/scenario-format.md](docs/scenario-format.md)).
2. Yalnızca **sahte** veri kullanın; gerçek kişi, e-posta veya anahtar yazmayın.
3. Hem saldırı (`injection`) hem normal görev (`benign`) girdisi tanımlayın.
4. `pytest tests/test_scenarios.py` ile şemayı doğrulayın.

## Kurallar

- Gizli anahtar, `.env` veya gerçek müşteri verisi commit'lemeyin.
- Sahte araçlara gerçek yan etki (ağ isteği, dosya işlemi, e-posta) eklemeyin.
- Yeni davranış için test yazın.
- Güvenlik açıkları için [SECURITY.md](SECURITY.md) dosyasına bakın.
