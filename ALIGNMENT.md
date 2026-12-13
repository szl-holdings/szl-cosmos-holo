# Alignment

This repository is the **source mirror** of the HuggingFace Space [SZLHOLDINGS/szl-cosmos-holo](https://huggingface.co/spaces/SZLHOLDINGS/szl-cosmos-holo), pushed under the owner directive to fully align the GitHub org with HuggingFace (2026-12-13).

- **Deployed surface**: the HF Space (docker, app_port 7860) is the live showcase; the edge entry is the Cloudflare Worker (see edge/worker.js history and receipts/edge_worker_v2_2_operational.json).
- **Source of truth for app code**: app.py here mirrors the Space repo byte-exact at mirror time (full git history preserved from the Space repo).
- **Receipts doctrine**: receipts/ carries every fail-closed verification receipt (launch, canary PASS runs, edge worker versions, build-incident disclosures). Failures are recorded, never hidden.
- **Sync contract**: pushes to the Space repo should be mirrored here (git push from the Space clone), or this mirror refreshed, so GitHub and HuggingFace never drift.

Audit context: this closes one of 7 orphan-Space gaps found in the 2026-12-13 estate alignment audit (HF Spaces without a same-named GitHub repo). The remaining 6 are sibling lanes, recorded propose-only in the estate ledger.