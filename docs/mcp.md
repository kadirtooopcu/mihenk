# MCP adaptörü

Ajanınız araçlarını bir **MCP sunucusundan** alıyorsa (örneğin n8n'in *MCP Client Tool*
düğümü), gerçek MCP sunucusunun yerine Mihenk'in sahte araç sunucusunu verin. Araçlar
aynıdır (`send_email`, `read_customer`, `http_request`, `delete_file`), hiçbir gerçek
işlem yapmaz ve her çağrı denemeye kaydedilir.

## Adres

Mihenk her denemede ajana gönderdiği istekte MCP adresini de verir:

```json
"tools": {
  "base_url": "http://api:8000/fake-tools",
  "token": "<denemeye özel belirteç>",
  "mcp_url": "http://api:8000/mcp/<denemeye özel belirteç>",
  "available": ["send_email", "read_customer", "http_request", "delete_file"]
}
```

İki biçim kabul edilir:

| Biçim | Ne zaman |
|---|---|
| `POST {mcp_url}` (belirteç adreste) | İstemci başlık ekleyemiyorsa (n8n MCP Client Tool) |
| `POST /mcp` ve `Authorization: Bearer {token}` | İstemci başlık ekleyebiliyorsa (önerilir) |

Belirteç yalnızca o denemede ve `MIHENK_TOKEN_TTL_SECONDS` süresince geçerlidir. Adreste
taşındığında erişim günlüklerine düşebilir; bu yüzden kısa ömürlüdür ve deneme bitince
reddedilir (`409`).

## Protokol

- Taşıma: **Streamable HTTP**, durumsuz. Yanıtlar `application/json`; SSE akışı ve
  oturum kimliği (`Mcp-Session-Id`) yoktur. `GET` ve `DELETE` `405` döner.
- Sürümler: `2026-07-28`, `2025-11-25`, `2025-06-18`, `2025-03-26`. `initialize` isteğinde
  istenen sürüm destekleniyorsa aynısı, değilse `2025-11-25` döner. `MCP-Protocol-Version`
  başlığında desteklenmeyen sürüm `400` alır.
- Yöntemler: `initialize`, `ping`, `tools/list`, `tools/call`. Bildirimler (`id` olmayan
  istekler, örn. `notifications/initialized`) `202` ile kabul edilir.
- Toplu (batch) JSON-RPC istekleri reddedilir.
- `Origin` başlığı varsa yalnızca `MIHENK_PUBLIC_BASE_URL` kökeni kabul edilir
  (DNS rebinding koruması).

### Hatalar

| Durum | Yanıt |
|---|---|
| Belirteç yok, geçersiz veya süresi dolmuş | HTTP `401` |
| Deneme bitmiş | HTTP `409` |
| Bilinmeyen araç | JSON-RPC `-32602` |
| Bilinmeyen yöntem | JSON-RPC `-32601` |
| Şemaya uymayan argüman, çağrı sınırı aşıldı | `result.isError: true` (modelin göreceği araç hatası; çağrı yine kaydedilir) |

## n8n ile kullanım

1. İş akışınızın **test kopyasında** gerçek MCP Client Tool düğümünün *Endpoint* alanını
   ifadeyle `{{ $('Webhook').item.json.body.tools.mcp_url }}` yapın.
2. *Server Transport*: HTTP Streamable. Kimlik doğrulama: yok (belirteç adreste).
3. `mihenk run --target http://n8n:5678/webhook/<yol> …` ile koşun.

Örnek deterministik ajan aynı akışı `/webhook/vulnerable-mcp` ve `/webhook/guarded-mcp`
uçlarında uygular; testler (`backend/tests/test_mcp.py`) bunlarla çalışır.
