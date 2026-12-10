# Frontier execution plan — Nemotron (orchestration seat), 2026-12-09

Scope: SZLHOLDINGS/szl-cosmos-holo — (a) real x402 pay-per-request wiring, (b) Cloudflare custom domain, (c) receipts trail.
Doctrine: fail-closed, receipts before claims, readiness never faked, no secrets.

1. Audit Space config + gateway contract; verify HF_SPACE_ID, INFERENCE_URL, x402_FACILITATOR_URL present. Fail-closed: missing env var → halt. Receipt: audit.log (sha256).
2. Implement x402 middleware in Space: inject x-payment header via facilitator on each /infer call. Fail-closed: facilitator 4xx/5xx → reject request, return 402. Receipt: x402_integration.py (git commit hash).
3. Load-test x402 flow: 10 paid requests, verify USDC transfer on Base Sepolia, latency <2s. Fail-closed: any failed payment or >2s → rollback middleware. Receipt: loadtest_results.json (signed).
4. Provision Cloudflare zone for cosmos.szlholdings.com; create CNAME → szlholdings-szl-cosmos-holo.hf.space; enable Proxy, TLS Full (Strict). Fail-closed: DNS propagation fail or TLS mismatch → revert DNS. Receipt: cloudflare_dns_export.yaml (timestamped).
5. Configure Cloudflare Access policy: allow public GET, block POST except via x402-verified Workers route. Fail-closed: policy misapply → 403 on healthcheck → rollback. Receipt: access_policy.json (audit log ref).
6. Deploy Cloudflare Worker: intercept POST → verify x402 receipt via facilitator → forward to Space. Fail-closed: Worker deploy fail or verification bypass → disable route. Receipt: worker_bundle.js (sha256 + deploy ID).
7. End-to-end smoke test: 5 paid requests via custom domain, confirm inference + receipt chain. Fail-closed: any step fails → disable Worker, revert DNS. Receipt: e2e_smoke.log (signed by CI).
8. Generate launch receipts bundle: concat audit.log, loadtest_results.json, e2e_smoke.log, git diff, Cloudflare audit export. Fail-closed: missing artifact → halt publish. Receipt: launch_receipts_<ts>.tar.gz (detached sig).
9. Publish receipts bundle to IPFS + pin to estate gateway; record CID in on-chain registry (SZLReceipts contract). Fail-closed: IPFS pin fail or tx revert → retry 3x then halt. Receipt: ipfs_cid.txt + tx_hash (verified).
10. Post-launch monitor: 30-min canary (1 req/min), alert on error rate >0% or p99 >3s. Fail-closed: alert fires → auto-disable Worker, page on-call. Receipt: canary_metrics.json (signed).

Status: step 1 partial (no Cloudflare token on device — step 4 blocked, owner-gated). Steps 2-3 in progress via Kimi Pro manual-work artifacts.
