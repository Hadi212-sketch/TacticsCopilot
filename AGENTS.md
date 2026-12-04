# Repository instructions

- Work from the TacticsCopilot repository root. Never edit the parent workspace.
- Preserve the pinned environments and external assets. Do not move or delete
  the app venv, model Python, foundation, adapter or prepared RAG corpus.
  See the launcher's presentation-machine defaults and the local setup guide
  for portable configuration.

## Launch command
```powershell
& '.\Run-TacticsCopilot.ps1'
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
