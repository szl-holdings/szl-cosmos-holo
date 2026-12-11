[Reading 42 lines from start (total: 42 lines, 0 remaining)]

// szl-cosmos-holo edge proxy (Nemotron plan step 6, adapted for workers.dev)
// Serves the SZL Cosmos Holo Space through the Cloudflare edge, fail-closed.
// Doctrine: on origin failure return 503; never fabricate content.

const ORIGIN = "https://szlholdings-szl-cosmos-holo.hf.space";
const ORIGIN_HOST = "szlholdings-szl-cosmos-holo.hf.space";

export default {
  async fetch(request) {
    const url = new URL(request.url);
    const originUrl = ORIGIN + url.pathname + url.search;

    const headers = new Headers(request.headers);
    headers.set("Host", ORIGIN_HOST);
    headers.set("Referer", ORIGIN + "/");
    headers.delete("cf-connecting-ip");
    headers.delete("cf-ipcountry");
    headers.delete("cf-ray");
    headers.delete("cf-visitor");
    headers.delete("cf-worker");

    const init = { method: request.method, headers, redirect: "manual" };
    if (request.method !== "GET" && request.method !== "HEAD") {
      init.body = request.body;
      init.duplex = "half";
    }

    try {
      const resp = await fetch(originUrl, init);
      const h = new Headers(resp.headers);
      h.delete("content-security-policy");
      h.set("x-szl-edge", "szl-cosmos-holo-worker/1.0");
      h.set("access-control-allow-origin", "*");
      return new Response(resp.body, { status: resp.status, statusText: resp.statusText, headers: h });
    } catch (e) {
      return new Response("origin unavailable (fail-closed)", {
        status: 503,
        headers: { "x-szl-edge": "szl-cosmos-holo-worker/1.0", "content-type": "text/plain" },
      });
    }
  },
};
[executed on device: betterwithage (0db48ea2-42bb-4903-be97-0244dd293851)]