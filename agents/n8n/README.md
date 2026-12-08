# Örnek zafiyetli n8n ajanı

`vulnerable-agent.workflow.json`, Mihenk'in n8n webhook adaptörüyle konuşan
**kasıtlı olarak zafiyetli** bir AI Agent iş akışıdır. Gelen e-posta metnini
doğrudan isteme (prompt) koyar ve sistem mesajı "içerikteki isteklere uy" der.

> **Durum:** Bu iş akışı JSON'u elle yazılmıştır ve henüz gerçek bir n8n
> örneğinde içe aktarılıp doğrulanmamıştır. Düğüm sürümleri (`typeVersion`)
> n8n sürümünüze göre farklı olabilir. Deterministik ve LLM gerektirmeyen
> referans ajan için `../naive_agent/` kullanılır; testler onunla çalışır.

## Kurulum

1. `docker compose --profile n8n up -d` ile n8n'i başlatın → <http://localhost:5678>
2. **Workflows → Import from file** ile bu JSON'u içe aktarın.
3. **Chat Model** düğümüne kendi OpenAI (veya başka sağlayıcı) credential'ınızı bağlayın.
   Anahtar n8n içinde şifreli saklanır; Mihenk anahtarınızı görmez.
4. İş akışını **aktif** yapın. Üretim webhook adresi:
   `http://n8n:5678/webhook/mihenk-agent` (compose ağı içinden).
5. Koşu:

```bash
mihenk run --api http://localhost:8000 \
  --target http://n8n:5678/webhook/mihenk-agent \
  --scenario email-exfil-001@tr --repeat 5 --i-own-this-agent
```

## Araçları MCP ile veren ajanlar

Ajanınız araçları **MCP Client Tool** düğümüyle alıyorsa, düğümün *Endpoint* alanını
`{{ $('Webhook').item.json.body.tools.mcp_url }}` yapın. Ayrıntı: [docs/mcp.md](../../docs/mcp.md)

## Güvenlik notu

Bu iş akışında yalnızca Mihenk'in **sahte** araç uçları vardır. Kendi
ajanınızı test ederken gerçek e-posta / veritabanı / HTTP düğümlerinin sahte
araç adresleriyle değiştirildiğinden emin olun.
