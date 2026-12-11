
// szl-cosmos-holo edge Worker v2 — estate edge entry (Nemotron plan steps 6+10 scaffold)
// Routes:
//   /__szl/health        -> edge health JSON (fail-closed origin probes)
//   /v1/*  /infer/*      -> x402-metered inference gateway (payment headers passed through untouched)
//   everything else     -> SZL Cosmos Holo showcase Space
// Doctrine: fail-closed 503 on origin failure; x402 402 responses passed through verbatim; never fabricate content.

const SPACE = "https://szlholdings-szl-cosmos-holo.hf.space";
const SPACE_HOST = "szlholdings-szl-cosmos-holo.hf.space";
const GATEWAY = "https://inference.a-11-oy.com";
const GATEWAY_HOST = "inference.a-11-oy.com";

const HOP_HEADERS = ["cf-connecting-ip", "cf-ipcountry", "cf-ray", "cf-visitor", "cf-worker"];

async function proxy(request, originBase, originHost) {
  const url = new URL(request.url);
  const originUrl = originBase + url.pathname + url.search;
  const headers = new Headers(request.headers);
  headers.set("Host", originHost);
  headers.set("Referer", originBase + "/");
  for (const h of HOP_HEADERS) headers.delete(h);

  const init = { method: request.method, headers, redirect: "manual" };
  if (request.method !== "GET" && request.method !== "HEAD") {
    init.body = request.body;
    init.duplex = "half";
  }

  try {
    const resp = await fetch(originUrl, init);
    const h = new Headers(resp.headers);
    if (originHost === SPACE_HOST) h.delete("content-security-policy");
    h.set("x-szl-edge", "szl-cosmos-holo-worker/2.0");
    h.set("access-control-allow-origin", "*");
    // x402 payment headers (PAYMENT-REQUIRED, PAYMENT-RESPONSE, X-PAYMENT*) pass through untouched.
    return new Response(resp.body, { status: resp.status, statusText: resp.statusText, headers: h });
  } catch (e) {
    return new Response("origin unavailable (fail-closed)", {
      status: 503,
      headers: { "x-szl-edge": "szl-cosmos-holo-worker/2.0", "content-type": "text/plain" },
    });
  }
}

async function probeOrigin(base) {
  const t0 = Date.now();
  try {
    const r = await fetch(base + "/config", { method: "GET", redirect: "manual" });
    return { ok: r.status >= 200 && r.status < 500, status: r.status, ms: Date.now() - t0 };
  } catch (e) {
    return { ok: false, status: 0, ms: Date.now() - t0, error: "unreachable" };
  }
}

export default {
  async fetch(request) {
    const url = new URL(request.url);

    if (url.pathname === "/__szl/health") {
      const [space, gateway] = await Promise.all([probeOrigin(SPACE), probeOrigin(GATEWAY)]);
      const body = JSON.stringify({
        edge: "szl-cosmos-holo-worker/2.0",
        utc: new Date().toISOString(),
        space, gateway,
        fail_closed: "origins reporting unreachable are surfaced as ok:false; nothing is faked",
      });
      return new Response(body, {
        status: 200,
        headers: { "content-type": "application/json", "x-szl-edge": "szl-cosmos-holo-worker/2.0" },
      });
    }

    if (url.pathname.startsWith("/v1/") || url.pathname.startsWith("/infer")) {
      return proxy(request, GATEWAY, GATEWAY_HOST);
    }
    return proxy(request, SPACE, SPACE_HOST);
  },
};
[executed on device: betterwithage (0db48ea2-42bb-4903-be97-0244dd293851)]