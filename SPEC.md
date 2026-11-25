# Interim feedback specification

## Lecturer feedback pillars
- **A — Full-match Q&A:** Support questions across the full match with optional Step 02 sequence selection. Locate evidence across 90 or 120 minutes and stoppage time, grounding prompts compactly. Adapt the interface, question starters and snapshot view to the selected scope.
- **B — Catalogue:** Scope the catalogue strictly to FIFA World Cup Qatar 2022.
- **C — Key Match Moments:** Expand moments to cover all three StatsBomb offside forms, fouls, free kicks and corners using verified source fields.
- **D — Broadcast media sync:** Support local broadcast files in `.local_media/` with ffmpeg-backed frame and clip endpoints, and an optional `embed_url` iframe modal. Gracefully fall back when media or ffmpeg is unavailable.
- **E — Experience and synthesis:** Use natural human UI copy; show a five-stage technical pipeline bar with clean SVGs; fix the three live UI display bugs; improve Mode C synthesis depth and broad-question routing reliability.

## Core architecture invariants
Deterministic Shapely geometry computes all numbers; the VLM never invents distances or counts. Avoid causal claims. State visible-area and anonymous-player limits explicitly and attribute StatsBomb data.

## Frozen / Must-Not-Change Modules & Assets
- Core deterministic geometry formulas: `src/tacticscopilot/metrics.py` and `src/tacticscopilot/spatial.py`.
- Authenticated RAG corpus trust pins, receipts and retrieval contracts: `src/tacticscopilot/ai/retrieval_index.py`, `src/tacticscopilot/ai/literature_evidence_adapter.py`, and `src/tacticscopilot/integration/literature_setup.py`.
- Runtime-imported `tests/run_ambiguity_routing_repair.py` and `tests/run_step114_assessment_recovery.py`.
- Existing working sequence browsing, 3D-style snapshot stack, interactive 17-metric chart, Start/Middle/End pitch views, and 3D shot moment view (`src/tacticscopilot/storyboard.py`, `src/tacticscopilot/shot_moment_3d.py`).
- Pinned foundation model and v6 LoRA adapter; external `0f4618e` PDF and ZIP deliverables.
