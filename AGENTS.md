# Repository instructions

- Repository root: `C:\Users\Hoofdgebruiker\Documents\Generative AI\TacticsCopilot`. Never edit the parent workspace `C:\Users\Hoofdgebruiker\Documents\Generative AI`.
- Pinned environments and external assets — DO NOT MOVE OR DELETE:
  - App Python: `C:\Users\Hoofdgebruiker\Documents\Generative AI\TacticsCopilot\.venv\Scripts\python.exe`
  - Model Python: `C:\Users\Hoofdgebruiker\Documents\Generative AI\TacticsCopilot-Hadi-previous\.local_corpus\qwen-v6-py313\Scripts\python.exe`
  - Qwen3-VL-4B-Instruct foundation: `C:\Users\Hoofdgebruiker\AppData\Local\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\TacticsCopilot\edd768e\TacticsCopilot_Hadi_Model_Assets\foundation\`
  - v6 LoRA adapter: `C:\Users\Hoofdgebruiker\AppData\Local\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\TacticsCopilot\edd768e\TacticsCopilot_Hadi_Model_Assets\adapter\`
  - Prepared RAG corpus: `C:\Users\Hoofdgebruiker\Documents\Generative AI\TacticsCopilot\.local_corpus\prototype-literature\`

## Launch command
```powershell
Set-Location -LiteralPath 'C:\Users\Hoofdgebruiker\Documents\Generative AI\TacticsCopilot'
& '.\.local_corpus\rag-restoration-20261107\Start-Verified-RAG.ps1'
```

## Verification commands
```powershell
$env:PYTHONPATH = 'src;tests'
.\.venv\Scripts\python.exe -m pytest tests/test_local_web.py tests/test_assisted_workspace.py tests/test_intelligence_workflow.py tests/test_ai_retrieval.py tests/test_ai_literature_adapter.py -q
node --test tests/frontend_language.test.cjs
```

## Critical technical gotchas
1. `src/tacticscopilot/web_assets/index.html` is 8.95 MB. NEVER read or dump it in full; use targeted searches and small line slices only.
2. `tests/run_ambiguity_routing_repair.py` and `tests/run_step114_assessment_recovery.py` are imported at runtime. NEVER delete, rename or break them.
3. The model has a 6,144-token ceiling and RAG excerpts have a 600-character per-passage cap. Mode B already uses approximately 5,785 / 6,144 tokens; all new full-match evidence injected into prompts must stay strictly compact.
4. Preserve Mode C and routing reliability, graceful fallback to verified facts, and the 390s worker timeout.
5. Preserve RAG trust pins and receipts (`docs/RAG_LOCAL_SETUP.md`) and copyright hygiene. NEVER commit or zip external model weights, `.local_media/` broadcast videos or frames, or the 29 private-preview profile photos.

## Strict scope lock
One task per fresh Codex chat. Edit only files explicitly required by the active task. Do not invent APIs or StatsBomb fields. Never overwrite external `0f4618e` deliverables.

## Mandatory structured end-of-task handoff
Use these fields: `TASK ID`, `BRANCH & COMMIT`, `FILES CHANGED`, `VERIFICATION RESULTS` (exact command and pass/fail counts), `KEY DECISIONS / GOTCHAS OBSERVED`, `READY FOR NEXT TASK`.
