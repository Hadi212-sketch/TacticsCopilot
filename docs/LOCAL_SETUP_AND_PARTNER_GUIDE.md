# TacticsCopilot Local Setup and Partner Guide

This guide is for a clean Windows checkout. The demo runs on the local computer;
it does not publish a web service or send football images to an outside model.

## What the repository includes

The branch contains the web prototype, Python data and evidence code, local tool
integration, tests, and documentation. The site includes match search, key
moments, three real event-associated views, observed-only measurements, several
interactive chart types, and a source-bound 3D-style shot view for eligible shot
events. Its loading animation only indicates that a source view is being prepared.

It does **not** include StatsBomb raw data, private literature files, model weights,
the local model virtual environment, or private runtime outputs. These items are
excluded intentionally. A clean clone can run the deterministic prototype after
installing the application requirements. Model-enabled use additionally requires
authorized offline copies of the exact foundation, adapter, and literature corpus.

The local AI is an experimental research mode, not a qualified release. Its
image-assisted mode may fail or fall back to text facts. Such a fallback does not
mean the model inspected the image. Independent benchmark labels and the official
A/B/C evaluation remain pending.

## Clone and install the application

In PowerShell, choose a new folder and clone the branch:

```powershell
git clone --single-branch --branch feat/interim-feedback `
  https://github.com/Hadi212-sketch/TacticsCopilot.git `
  'C:\TacticsCopilot'
Set-Location -LiteralPath 'C:\TacticsCopilot'
git status --short --branch
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

The current presentation/RAG checkout was verified with application Python
3.13.5. Hamzzah's earlier application handoff used Python 3.14.3. Use the versions
pinned in `requirements.txt` (including StatsBombPy 1.22.0, Shapely 2.1.2, Matplotlib
3.11.2, and MCP 2.3.0). The app retrieves the public StatsBomb Open Data source
when needed, so internet access is required for source retrieval. Raw match files
are not copied into this repository.

For an existing checkout, use the branch-specific commands and private-asset
checklist in [the current partner handoff](PARTNER_PRESENTATION_RAG_HANDOFF.md).
An ordinary pull on a different branch does not bring in these changes.

## Start the deterministic website

This mode provides match browsing, key moments, source snapshots and verified
measurements without loading the local model:

```powershell
$env:PYTHONPATH = 'src;tests'
.\.venv\Scripts\python.exe -m tacticscopilot.web --port 8765
```

Open `http://127.0.0.1:8765/`. The catalogue is a demo catalogue, not the frozen
research benchmark. A key-moment view is one event-associated snapshot, not a
video replay. The three-panel viewer shows separate saved observations; its
crossfade and spotlight are interface effects and do not claim player movement.
The 3D-style shot view is offered only when that exact event has the required
verified endpoint and camera snapshot.

Stop the server with **Ctrl+C in the terminal that started it**. Do not start a
second server on the same port. If port 8765 is already occupied, inspect the
owning process before stopping it.

## Enable the local research model

The model runs in a separate, pinned offline Python environment. Before starting,
obtain the authorized foundation, exact adapter and verified offline literature
corpus from the owner using an approved private transfer. Verify them against the
manifests and handoff records under `corpus/` and `docs/STEP114_AMBIGUITY_ROUTING_REPAIR.md`.
Do not commit these assets or copy a virtual environment from another computer.

On the tested laptop, the model stack used Python 3.13.5, Torch 2.9.1+cu128,
Transformers 5.17.0, and PEFT 0.21.2. Hardware and portability to other GPUs are
not guaranteed. Supply paths to the corresponding local assets; these example
variables must be adjusted on the receiving computer:

```powershell
$env:PYTHONPATH = 'src;tests'
$modelPython = 'D:\TacticsCopilot-Assets\venv\Scripts\python.exe'
$foundation = 'D:\TacticsCopilot-Assets\foundation'
$adapter = 'D:\TacticsCopilot-Assets\adapter'
$literature = 'D:\TacticsCopilot-Assets\prototype-literature'
$privateRun = Join-Path $env:LOCALAPPDATA ('TacticsCopilot\run-' + [guid]::NewGuid().ToString('N'))

.\.venv\Scripts\python.exe -m tacticscopilot.web --port 8765 `
  --enable-research-model `
  --model-python $modelPython `
  --foundation $foundation `
  --adapter $adapter `
  --corpus-root $literature `
  --private-root $privateRun
```

The first B/C request loads the model and can take several minutes. Mode A shows
verified facts only; B adds a text explanation and local research; C additionally
attempts image-assisted explanation. C is experimental, can fall back or fail, and
must not be described as having visually inspected a snapshot unless its output
explicitly confirms that path. No internet search or hosted model call is made by
the local model worker.

`--private-root` stores local render inputs and worker state. Keep it private and
outside Git. Use a new path for each run. The browser binds to loopback only.

## Restore local literature retrieval

See [local RAG setup](RAG_LOCAL_SETUP.md) for preparing and verifying the authorized
four-source literature context. The website automatically selects a prepared
`.local_corpus/prototype-literature` folder. An explicit `--corpus-root` overrides
that selection. Every retrieval still requires the original source and index
checks; the prepared-folder marker alone does not authenticate any content.

## Use the demo

1. Search for a team, match or stage and select a supported match.
2. Choose an available complete transition sequence, or open **Key match moments**.
3. For a sequence, use **Start**, **Middle**, **End**, or **Play**. The short
   pitch animation is a transition between panels in the interface; anonymous
   player dots are not linked or interpolated across snapshots.
4. Select a measurement to switch between its matching interactive chart.
   Counts describe camera-visible rows, not a full team. Distances use pitch-map
   units; areas use squared pitch-map units.
5. Open a key-moment snapshot to see the exact associated camera frame. If it is
   absent, the interface reports that and does not substitute another frame.
6. Ask a question in an AI-enabled mode if the model assets are configured.
   Treat generated prose as a draft and use the verified facts and source warnings
   alongside it.

## Checks and troubleshooting

Use a Git clone for the full suite. Some tests require Git history and index
metadata. For a submission ZIP, use the smoke tests in the README.

```powershell
$env:PYTHONPATH = 'src;tests'
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

- **`No module named tacticscopilot`:** run from the repository root and set
  `$env:PYTHONPATH = 'src;tests'` in that PowerShell session.
- **Port in use:** stop only the process that owns port 8765, or select a free
  port with `--port` and open that matching loopback URL.
- **No matches/source unavailable:** check internet access to the public
  StatsBomb Open Data source and retry. The prototype does not substitute another
  match or frame.
- **Model not enabled:** restart with `--enable-research-model` and all required
  local model/corpus paths. The deterministic mode remains usable without them.
- **Model fails or gives a text-only response:** check the separate model
  environment and exact asset hashes. Do not treat a fallback as visual review
  or tune the model against the final benchmark.
- **Old in-memory job after restart:** start the analysis again; server jobs are
  held in memory and are not part of the Git checkout.

The broad scientific limitations, pair-review status, and remaining course work
are in `docs/PROJECT_COMPLETION_CHECKLIST.md` and `docs/HADI_AI_PROJECT_HANDOFF.md`.
