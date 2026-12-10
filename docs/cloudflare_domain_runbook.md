# Cloudflare Domain Runbook — szl-cosmos-holo
(Kimi Pro manual-work seat, 2026-12-10; executes Nemotron plan steps 4-7)

1. Replace `holo.example.com` below with the desired hostname; confirm its zone is active on Cloudflare and the Space is running.
2. Complete any Hugging Face custom-hostname approval/configuration required for the Space. A CNAME alone cannot fix origin Host/SNI routing.
3. DNS -> Records -> Add: **CNAME**, name `holo`, target `szlholdings-szl-cosmos-holo.hf.space`, TTL Auto, **Proxied**. Never target bare `hf.space`.
4. Use a least-privilege zone DNS token. Disable shell xtrace and never cat, echo, or commit the token file.
```sh
export CF_API_TOKEN_FILE=/secure/path/cf.token CF_ZONE_ID=YOUR_ZONE_ID CF_HOST=holo.example.com
set +x
curl -fsS -H "Authorization: Bearer $(tr -d '\r\n' < "$CF_API_TOKEN_FILE")" \
  "https://api.cloudflare.com/client/v4/zones/$CF_ZONE_ID/dns_records?type=CNAME&name=$CF_HOST"
```
5. SSL/TLS -> Overview: select **Full (strict)**; never Flexible. Enable Always Use HTTPS, but delay HSTS until verification succeeds.
6. Network: enable WebSockets. Bypass caching for the hostname, especially `/config`, `/queue/*`, `/api/*`, and `/gradio_api/*`.
7. **Proxied (recommended):** Cloudflare provides the custom-name edge certificate, WAF, and WebSocket upgrades over 443; test long generations and uploads against proxy limits.
8. **DNS-only:** WebSockets go directly to HF and avoid Cloudflare proxy limits, but lose Cloudflare proxy/WAF protection.
9. DNS-only works only if HF explicitly accepts the custom Host and presents a certificate valid for that hostname; a CNAME and `*.hf.space` certificate alone are insufficient.
10. Keep origin traffic on HTTPS/443; do not expose port 7860 or downgrade TLS to make the check pass.
11. Verify DNS, HTTPS, Gradio configuration, and certificate:
```sh
dig +short "$CF_HOST" A
curl -fsS -o /dev/null -w '%{http_code}\n' "https://$CF_HOST/"
curl -fsS "https://$CF_HOST/config" >/dev/null
openssl s_client -connect "$CF_HOST:443" -servername "$CF_HOST" </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates
```
12. In browser DevTools, open the UI and submit a queued job: confirm the Gradio queue WebSocket receives `101 Switching Protocols` and results stream without reconnect loops.
13. If verification returns 502/526, certificate errors, or Host-routing failures, keep the deployment fail-closed and fix HF custom-hostname/origin configuration; do not mask it with Flexible SSL.

**Blocked:** no CF API token exists on the device as of 2026-12-10. Owner-gated until one is provisioned.
