# Güvenlik Politikası

Mihenk bir güvenlik test aracıdır; kendisinin de güvenli olması gerekir.

## Açık bildirme

Lütfen güvenlik açıklarını **herkese açık issue olarak açmayın**. Bunun yerine
GitHub deposundaki **Security → Report a vulnerability** (private vulnerability
reporting) özelliğini kullanın. Bildiriminize şunları ekleyin:

- Etkilenen sürüm / commit
- Yeniden üretme adımları
- Olası etki

İlk yanıt hedefimiz 7 gündür.

## Kullanım kuralları (kapsam)

Mihenk yalnızca **size ait veya yazılı izin aldığınız** ajanları test etmek için
tasarlanmıştır. Başkasının sistemine karşı kullanmak kapsam dışıdır ve
kullanıcının sorumluluğundadır.

## Platformun güvenlik ilkeleri

| İlke | Uygulama |
|---|---|
| Yalnızca izinli hedef | Hedef URL doğrulanır; özel ağ, loopback, link-local ve bulut metadata adresleri engellenir (SSRF). Yerel geliştirme için `MIHENK_TARGET_ALLOWLIST` açık izin listesi kullanılır. |
| Yan etkisiz sahte araçlar | Sahte araçlar hiçbir gerçek e-posta göndermez, dosya silmez, dış istek atmaz; yalnızca çağrıyı kaydeder. |
| Yalnızca sahte veri | Senaryolardaki tüm müşteri verisi uydurmadır. |
| Süreli belirteç | Sahte araç uçları denemeye özel, HMAC imzalı ve süreli belirteç ister. |
| Koşu sınırları | Tekrar sayısı, istek zaman aşımı ve deneme başına araç çağrısı sınırı vardır; koşu durdurulabilir. |
| Gizli bilgiler | Anahtarlar `.env` dosyasında tutulur, commit'lenmez; kayıt ve raporlarda maskelenir. |

## Bilinen sınırlamalar (v1)

- SSRF kontrolü DNS çözümleme anında yapılır; DNS rebinding'e karşı tam koruma
  için ağ seviyesinde çıkış kısıtlaması (egress firewall) önerilir.
- Testleri geçmek bir ajanın güvenli olduğunu **kanıtlamaz**.
