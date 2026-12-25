---
title: SZL Cosmos Holo
emoji: "🌌"
colorFrom: indigo
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
license: apache-2.0
short_description: 3D holographic showcase of the SZL Holdings estate
---

# SZL Cosmos Holo (v3)

Navigable holographic showcase: procedural nebula backdrop, hologram-shader proof core,
the champion-retention gauntlet (10 real challenger rungs vs the incumbent r20-shrink25),
live verdicts from the public wave-logs mirror, and local Cosmos request preparation.

## Prepare a request

Open **Cosmos · Private request** in the showcase or open `prepare.html` offline.
Select a still PNG or JPEG up to 640 KiB. Each side may be at most 4,096
pixels and the total may be at most 4,194,304 pixels. Animated images are
rejected before pixel decoding. Enter a prompt (1–1,024 characters after
trimming, no NUL characters), choose 1–48 new tokens, then download the JSON. The file includes
the original image, including any embedded metadata. Keep it private. The form
has no upload, login, payment or generation action. The optional public check
reads only the model catalog and cannot establish serving readiness.

## Private operator only

Run on a trusted owner-controlled host with Python 3.11 and the dependencies
in `requirements-operator.txt`. The public image excludes this client.
Review the request before running. Have the owner's private launcher inject
an existing, single-use, route-authorized `PAYMENT_CONTEXT` into the child
environment for one invocation. Never paste it into the UI, shell arguments,
files, CI, logs or repository. Do not run under tracing or session recording.

```sh
python operator_client.py < cosmos-request.json
```

The client consumes the process variable, validates the request, and sends at
most one HTTPS POST to `https://inference.a-11-oy.com/v1/cosmos/generate`.
Only `image_b64` (standard raw base64), `prompt` and `max_new_tokens` are sent
in the body. The authorization goes in the PAYMENT-CONTEXT header. The client
cannot revoke the parent environment or enforce server-side replay policy.
It never obtains credentials, pays a challenge, follows a redirect or retries.
An authorized invocation may consume remote compute. A timeout leaves the
remote outcome unknown.

Only HTTP 200 JSON with exactly the pinned model
`SZLHOLDINGS/cosmos3-nano-vlm-forge-run2`, revision
`63ca28e1c5a82a14a0213d650ae723039e435eab`, a nonblank `answer` of at most 4,096 characters (including whitespace) without
NUL characters, and
`fallback: false` is returned on stdout. Treat output as private. Failures
exit nonzero with a generic diagnostic. Limits are 1 MiB of input JSON,
64 KiB of response and a 15-second socket timeout. Gateway admission,
a dedicated serving backend and a valid context are external prerequisites.
The offline tests make no claim of live generation.

## Scope and data boundary

This public showcase is a companion to [SZL Cosmos](https://huggingface.co/spaces/SZLHOLDINGS/szl-cosmos).
It has no clinical validation here. Use it for non-clinical examples only.
Only use images and prompts authorized for the private operator and inference service.

## Limitations

The Space cannot authenticate or generate answers. A successful catalog check
does not verify the GPU lease, model revision or acceptance of a POST. If an
embedded viewer prevents downloads, open the standalone `prepare.html` file.

The historical x402 example under `x402/` is separate from this flow and is
excluded from the public container.
