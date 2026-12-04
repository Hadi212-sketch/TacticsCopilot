# TacticsCopilot

Evidence-grounded multimodal tactical analysis from football event data.

A HOWEST University of Applied Sciences Generative AI project (2026-2027)
by **Hadi Hleihel** and **Hamzzah Kattan**.

## Submission and demo

- [Technical report](deliverables/report/TacticsCopilot-Technical-Report-Final.pdf)
- [Defense presentation](deliverables/presentation/TacticsCopilot%20Presentation.pdf)

From the extracted ZIP or the feat/interim-feedback checkout on Windows,
open PowerShell in the project root and run:

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
$env:PYTHONPATH = 'src;tests'
.\.venv\Scripts\python.exe -m pytest -q tests/test_local_web.py tests/test_assisted_workspace.py tests/test_intelligence_workflow.py
~~~

For the complete suite, use the Git clone and run
`.\.venv\Scripts\python.exe -m pytest -q`. Some tests compare historical
Git objects or check tracked and ignored files.

The smoke tests above and deterministic Mode A require no model weights, private literature
or broadcast videos. Mode A fetches public StatsBomb Open Data on a new machine.
The model defaults are specific to the presentation machine. The prepared
corpus defaults to .local_corpus/prototype-literature. Configure the broadcast
manifest and authorized videos under .local_media/ and put ffmpeg on PATH.
Use the absolute launcher path to start from another working directory.

~~~powershell
$env:PYTHONPATH = 'src;tests'
.\.venv\Scripts\python.exe -m tacticscopilot.web --port 8765
~~~

## Full local demo

From the repository root on Windows, start the full local demo in PowerShell.

```powershell
& .\Run-TacticsCopilot.ps1
```

Wait for the ready message, then open [the local app](http://127.0.0.1:8765).
Press **Ctrl+C** in the same terminal to stop the server and its model worker.
The launcher checks authenticated BM25 retrieval and loads Qwen3-VL-4B-Instruct
with the v6 LoRA adapter before serving requests. It uses the local broadcast
manifest and ffmpeg for calibrated replays.

On a new laptop, follow the [local setup guide](docs/LOCAL_SETUP_AND_PARTNER_GUIDE.md),
[RAG setup guide](docs/RAG_LOCAL_SETUP.md) and
[broadcast calibration guide](docs/LOCAL_MEDIA_SYNC_GUIDE.md). Supply the local
paths with `-ModelPython`, `-Foundation`, `-Adapter` and `-CorpusRoot` as needed.

## Purpose and status

Event statistics describe what happened in a match but give limited insight into
spatial structure, spacing and defensive transitions. TacticsCopilot is a local
research prototype that combines authentic match records, camera-limited views,
deterministic measurements, local literature retrieval and optional local AI drafts.

The browser demo supports match search, recorded key moments, complete three-view
sequences, observed-only metrics, interactive charts, snapshot playback and a
match-linked 3D-style shot view where its exact source evidence is available. Its
expanded catalogue is demonstration material; it does not change the original
research benchmark. The AI remains experimental and is not a qualified release.

For clone, setup, launch, use, model prerequisites and troubleshooting, see the
[local setup and partner guide](docs/LOCAL_SETUP_AND_PARTNER_GUIDE.md),
[local workflow notes](docs/LOCAL_INTELLIGENCE_WORKFLOW.md) and
[Hamzzah-to-Hadi handoff](docs/HADI_AI_PROJECT_HANDOFF.md). Research status,
remaining human labels and evaluation limits are summarized in the
[project completion checklist](docs/PROJECT_COMPLETION_CHECKLIST.md).

## Technical approach

- A ReAct agent to select tools and assemble evidence-grounded answers.
- Model Context Protocol (MCP) tools for data access and tactical analysis.
- Retrieval-augmented generation (RAG) over appropriately licensed literature.
- A multimodal vision-language model (VLM) to interpret rendered tactical storyboards.
- Deterministic geometry for exact spatial measurements; the VLM will not estimate
  numerical geometry.

The intended evaluation compares deterministic, text-only and multimodal approaches;
independent student labels and the official A/B/C evaluation remain pending.
The intended analysis concerns historical matches, visible players and observed
patterns; it will not establish causality or provide continuous player tracking.

## Proposed data and attribution

The proposed dataset is **StatsBomb Open Data for the 2022 FIFA World Cup**:
event logs and available event-associated 360 freeze frames for selected matches.
Availability of the necessary event and 360 data will constrain supported analyses.

Data source: **StatsBomb** ([StatsBomb Open Data](https://github.com/statsbomb/open-data)).
Any future use, analysis and visualisation must comply with the applicable
StatsBomb Open Data agreement and attribution requirements. Raw StatsBomb data
is not included in this repository and must not be committed.

Private model weights, local model environments and literature source caches are
also kept outside Git. A fresh clone needs separately authorized local copies for
model-enabled operation; deterministic browsing and preview setup is documented in
the partner guide.

See [CONTRIBUTING.md](CONTRIBUTING.md) for branch ownership and review rules.
