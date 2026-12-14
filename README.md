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
live fail-closed verdicts from the public wave-logs mirror, and the x402-metered inference
gateway tab.

Estate doctrine: fail-closed, receipts before claims, readiness never faked.
Companion to SZLHOLDINGS/szl-cosmos (public evidence atlas).

## Scope and data boundary

The documented scope is a navigable holographic showcase with live fail-closed verdicts from the public wave-logs mirror and an x402-metered inference gateway tab. The excerpt does not state whether the repository is non-clinical or synthetic-only, and it does not define a patient-data or PHI boundary. These properties are UNKNOWN.

## Estate edge (Cloudflare)

Served through the estate's Cloudflare Worker — one entry for showcase + metered inference:

- **Edge URL:** https://szl-cosmos-holo.stephenlutar2.workers.dev (Worker v2, version 77974137)
- **Health (fail-closed):** https://szl-cosmos-holo.stephenlutar2.workers.dev/__szl/health
- **x402 inference:** POST https://szl-cosmos-holo.stephenlutar2.workers.dev/v1/chat/completions — returns the x402 402 payment challenge verbatim; pay exact USDC on Base and retry with proof (see [x402/x402_client.py](https://huggingface.co/spaces/SZLHOLDINGS/szl-cosmos-holo/blob/main/x402/x402_client.py))
- **Origin:** https://szlholdings-szl-cosmos-holo.hf.space


---
Governance: SZLHOLDINGS estate asset, provenance-governed (measured truth doctrine).

## What this is NOT

- It is not the SZLHOLDINGS/szl-cosmos public evidence atlas; it is a companion to that repository.
- It is not fail-open; the stated doctrine is fail-closed, receipts before claims, and readiness never faked.
- The x402 inference route is not payment-free; it returns a 402 payment challenge and requires exact USDC on Base, followed by a retry with proof.
- It is not pinned; the metadata sets `pinned: false`.
