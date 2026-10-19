# Step 1.2 - Verified StatsBomb data interface

Verified on 19 October 2026 for Hamzzah Kattan, branch `hamzzah/data-mcp`.
This implements retrieval and a structural join only. The scientific feasibility
verdict in [Step 1.1](data_feasibility.md) remains **PARTIAL**; this interface does
not validate transitions, visibility sufficiency or a 30-case benchmark.

Data source: **StatsBomb Open Data**, subject to its
[Public Data User Agreement](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/LICENSE.pdf).
The attribution, redistribution restrictions and external-inference questions
documented in Step 1.1 continue to apply. No raw datasets are redistributed.

![StatsBomb logo](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png)

## Setup and verification

Run from the repository root in PowerShell. The local `.venv` is ignored.
No system-wide packages or editable package installation are required.

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m pip check
.venv/Scripts/python -m pytest -q
$env:PYTHONPATH = (Resolve-Path src).Path
.venv/Scripts/python tests/smoke_data.py
```

The offline test suite blocks HTTP and uses only small, clearly synthetic
in-memory fixtures. The separate smoke script explicitly downloads official
data, prints aggregate checks, and does not write match JSON. Do not use Python's
`-O` option for these checks: the smoke script uses assertions.

## Interface contract

Import from `tacticscopilot.data` with `src` on the Python path:

| Function | Result |
| --- | --- |
| `list_supported_matches()` | List of nested match metadata from competition 43, season 106, in source order. |
| `get_events(match_id)` | Nested event dictionaries, retaining source insertion order and all event fields; statsbombpy adds `match_id`. |
| `get_frames(match_id)` | Nested frame dictionaries: one record per event UUID, containing `freeze_frame` players and `visible_area`, plus match context. Never one record per player. |
| `join_event_frames(match_id, events, frames)` | Ordered left join; each result contains `match_id`, `event`, and `frame`. The frame is explicitly `None` when unavailable. |
| `get_joined_events(match_id)` | Convenience retrieval plus the validated join. |

Retrieval rejects IDs absent from the current competition/season metadata, as
well as Boolean, string, non-positive or null match IDs. Membership does not
guarantee a frame for a particular event. Network calls always explicitly pass
`creds={}` and `fmt="dict"`; local StatsBomb API credentials are not used. Event
retrieval also passes `flatten_attrs=False`. No paid API or AI service is called.

The join requires records with the same explicit `match_id` as its argument.
This prevents a UUID in another match from being accidentally consumed. Mixed
matches or missing match context raise; they are not silently filtered. UUIDs
are treated as opaque identifiers, without changing their strings. Duplicate
frame UUIDs, duplicate event IDs at the adapter boundary, and orphan frames also
raise. The join is pure, makes independent deep copies, preserves caller order,
and allows empty offline inputs. It does not sort by UUID, timestamp or index.

Retrieval validates the non-empty dictionary returned for matches/events and
checks dictionary keys against record IDs. Event `index`, `period` and
millisecond-format `timestamp` must be structurally present. Frames require
finite numeric two-coordinate player locations and actual Boolean `actor`,
`teammate`, `keeper` values. Supplied non-empty polygons must have an even number
of coordinates and close; no topology or pitch-bound checks are performed.

`DataValidationError` reports malformed data, invalid match IDs, duplicates or
join problems. `DataAccessError` reports HTTP/network/decoding failures and
retains the original exception as its cause. Neither becomes an empty success.
An actual empty frame list remains `[]`; a join with it gives `frame=None` for
every event. An unavailable polygon and an unavailable frame are distinct.

At the join boundary, absent, null or empty visible areas and empty player lists
are preserved exactly. A frame can have no marked actor, an actor inconsistent
with event location, or keeper/team flags requiring review: these observations
are not rotated, corrected, dropped or relabelled. If statsbombpy itself raises
on a missing required source key (such as absent `visible_area` in its frame
projection), retrieval reports `DataValidationError`, preserving the cause.

`team` and `possession_team` stay separate. `teammate` remains actor-relative;
anonymous players gain no invented persistent identifiers. Coordinates stay in
StatsBomb units and their original orientation, including suspect observations.
Period-relative timestamps and shootout records remain intact. No interpolation,
candidate selection, geometry, storyboard, MCP, RAG, VLM or web components exist.

## Installed API and dependencies actually tested

Before implementation, the installed `statsbombpy` signatures and source for
`sb.matches`, `sb.events`, `sb.frames`, `public`, `entities`, `config` and
`api_client` were inspected. The official
[README](https://github.com/statsbomb/statsbombpy/blob/a90d179b9e60e6e3ac6844da1c1e3d418f77f502/README.md)
and [API implementation](https://github.com/statsbomb/statsbombpy/blob/a90d179b9e60e6e3ac6844da1c1e3d418f77f502/statsbombpy/sb.py)
were consulted. Public `sb.events(..., fmt="dict")` returns an insertion-ordered
dictionary keyed by event ID, whereas `sb.frames(..., fmt="dict")` returns a
list. `fmt="dataframe"` would explode frames into player rows; it is not used.

| Component | Tested version |
| --- | --- |
| Python | 3.14.3 (Windows) |
| statsbombpy | 1.22.0 |
| pytest | 9.1.1 |
| requests | 2.34.2 |
| requests-cache | 1.3.3 |
| pandas | 3.0.6 |
| numpy | 2.5.4 |

Direct dependencies are pinned in `requirements.txt`; the remaining installed
dependency versions above are recorded, rather than claiming a fully locked
transitive environment. `pip check` reported no broken requirements.

## Actual verification results

Offline: **51 tests passed**. Coverage includes UUID joins independent of frame
ordering, match scoping with reused IDs, missing frames, duplicates, orphan
frames, input order, flags, polygons, empty/null/malformed inputs, failure
propagation, no network access and preservation without coordinate repair.

The live smoke script measured the following, rather than generating results
from reference constants:

| Match | Events | Unique 360 UUIDs | Successful frame joins | Explicit missing frames |
| --- | ---: | ---: | ---: | ---: |
| 3869685, Argentina - France | 4,407 | 3,683 | 3,683 | 724 |
| 3869519, Argentina - Croatia | 3,806 | 3,127 | 3,127 | 679 |

The current API returned **64** supported matches. Both count pairs match Step
1.1. For both matches the smoke script independently downloads the pinned raw
source at `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb` and compares **every nested
value and source order**, allowing only the added `match_id`. Joined frames are
also checked against their corresponding source records. No duplicates or
orphans occurred. All **14** UUIDs cited in Step 1.1 for these two matches match
their indices, timestamps and frame availability. The two missing semifinal
observations and the suspect index-663 frame are preserved without correction.

**Discrepancies: none. Adapter/smoke runtime errors: none.** The package's
expected `NoAuthWarning` denotes public-only access, not an error; the smoke
script suppresses only that warning category. It does not suppress failures.

## Remaining upstream limitations

statsbombpy reads the moving official `master` branch, not a commit-pinned data
snapshot. Its public HTTP helper does not expose a timeout; network failures
propagate, but an unresponsive request is subject to upstream behavior. Its
dictionary conversion could collapse duplicate raw event IDs before the
adapter receives them; duplicate **frames** remain a list and are detected.
Its frame projection exposes the documented four keys and may omit future
additional root fields. The real-data comparison verifies the complete
currently audited records, not an untested future schema. A future source or
package change must be investigated if the smoke comparison fails.

No raw files, credentials or caches are tracked. statsbombpy's own request cache
is created in the system temporary directory; `.venv`, bytecode and pytest
caches are ignored. The Step 1.1 report is unchanged. Independent review is
required before any later project component begins.
