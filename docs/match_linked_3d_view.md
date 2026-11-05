# Match-linked 3D shot view

## What the user sees

The match's **Key moments** list and a selected sequence panel can show **Open this shot in 3D** only when that exact source event passes the availability checks below. The control is absent when the source does not support the view. It never switches to another event or match.

The local canvas combines one event-associated StatsBomb 360 frame with that shot event's recorded location and optional 3D `shot.end_location`. Players and the camera-visible polygon sit on the pitch plane. The shot endpoint is a separate elevated marker. The display supports orbiting and zooming; the player dots do not move.

## Source checks

The host retrieves the requested event and frame through the existing pinned, authenticated StatsBomb adapter. The event UUID must match the frame UUID within the requested match. The event must be a StatsBomb `Shot` with source ID/name pairs that agree. `shot.end_location` must contain three finite values whose x/y fall inside the StatsBomb 120 by 80 pitch bounds and whose height is nonnegative. The existing `build_evidence_view()` validates the frame, visible-area polygon, player flags, actor correspondence and event visibility. The event actor and event location must be camera-observed. Material actor/orientation/source contradictions fail closed.

Only observed player rows and the original camera polygon enter the local scene. Excluded rows contribute row references, counts and warnings; their locations are never sent to the browser. A scene response includes the pinned revision and canonical match event/frame record fingerprints. These are canonical JSON fingerprints after source verification, not raw HTTP-byte hashes.

The match browser exposes only small availability flags. It does not expose coordinates while listing matches or key moments. Scene coordinates are returned only to the same-origin local browser when the user explicitly opens an available scene. The scene is not sent through MCP, the model, an external service or an image-generation endpoint.

## What it does not show

- No measured ball-flight path, timing between start and endpoint, or video replay is available from these records; the view draws no path.
- StatsBomb 360 provides one event-associated snapshot, not continuous player tracking or 3D player bodies. It cannot establish player movement or persistent identity.
- Players outside the camera region may still be on the field. They are omitted from the drawing and called out as excluded observations.
- Source x/y values are not converted. The endpoint's raw z value is shown, while its vertical display is enlarged five times for legibility; the panel states this explicitly.
- The view does not establish pressure, causation, tactical success or benchmark eligibility.

## Real-source feasibility spot check

Checked against StatsBomb Open Data revision `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb` through the existing source adapter. Counts below are for the goal/penalty key-moment events returned by the current browser, not every shot in a match.

| Match | Competition | Key-moment events checked | 3D scene available | Main unavailable reasons |
|---|---|---:|---:|---|
| Netherlands–United States (`3869117`) | 2022 FIFA World Cup | 4 | 4 | None in this sample |
| Argentina–France (`3869685`) | 2022 FIFA World Cup | 17 | 6 | 3 records were not shot events; 2 had no associated 360 frame; 6 failed actor/event camera checks |
| Deportivo Alavés–Barcelona (`3773386`) | La Liga 2020/21 | 2 | 2 | None in this sample |

The exact selected Netherlands–United States transition reference (events 636/640/641) contains Pass, Pass and Ball Receipt events, so it has no shot panel to render in 3D. The same match's four key moments do have eligible scenes. A transition panel gets the 3D control only when that panel is itself a shot with an eligible endpoint and frame; the key-moment view is separate and uses the exact selected key event.

These checks establish data availability, not visual ground truth or benchmark eligibility. The scene remains a source visualization for human inspection.

## Why this route instead of SoccerNet-GAR

StatsBomb's official Open Data specification supports an optional third shot-end coordinate, and its Open Data repository distributes event records and selected 360 files in the same source system. This is the smallest direct join to the app's selected match/event and works in the currently supported competitions without adding another data provider.

SoccerNet-GAR is a promising future route for temporal tracking: its dataset card describes synchronized video and tracking over World Cup action windows. However, its repository currently requires an access request and acceptance of a SoccerNet NDA. It is World Cup-only, and the project has not verified an event-UUID mapping to the app's StatsBomb sequence references or reviewed whether its footage/tracking may be included in this product. It is not downloaded or used here. Revisit only after access, rights and cross-dataset identity/time alignment have been approved.

## Sources and reproduction

- [StatsBomb Open Data repository and terms](https://github.com/statsbomb/open-data): source file layout and attribution requirement.
- [StatsBomb Open Data Specification v1.1](https://github.com/hudl/open-data/blob/master/doc/StatsBomb%20Open%20Data%20Specification%20v1.1.pdf): event/shot fields and coordinate schema.
- [SoccerNet-GAR dataset card](https://huggingface.co/datasets/OpenSportsLab/SoccerNet-GAR): scope, modalities and gated access conditions.

No new Python or JavaScript dependency is added. Offline validation:

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -m pytest -q tests/test_shot_moment_3d.py tests/test_match_browser.py
node --check src/tacticscopilot/web_assets/app.js
```

The real spot check used `DemoFootballTools` and `build_overview()` over the three matches above; it retrieved source records through the existing pinned adapter and printed only match-level counts, availability and UUID-join success.

StatsBomb must be attributed in project outputs. No raw source records, 360 frames or rendered match images are stored by this feature.
