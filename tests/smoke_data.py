"""Explicit online smoke check. Prints derived summaries only; saves no raw data.

Run from the repository with PYTHONPATH=src. See docs/data_interface.md.
Data source: StatsBomb Open Data, under its applicable user agreement.
"""

from copy import deepcopy
from importlib.metadata import version
import json
import platform
import warnings

import requests
from statsbombpy.api_client import NoAuthWarning

from tacticscopilot.data import (
    get_events, get_frames, join_event_frames, list_supported_matches,
)

REVISION = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"
BASE = f"https://raw.githubusercontent.com/statsbomb/open-data/{REVISION}/data/"
# Reference assertions, never used to generate the actual measured results.
REFERENCES = {3869685: (4407, 3683), 3869519: (3806, 3127)}
# Every UUID cited in Step 1.1 for these two matches: index, timestamp, has frame.
EXAMPLES = {
    3869685: {
        "717e162e-f4ac-4fcc-8b83-68203056a327": (593, "00:16:08.427", True),
        "edc5ee78-9e1e-48e0-9777-36ea070ae49e": (594, "00:16:10.569", True),
        "f4878485-5372-42dc-82d1-5ad9778d5d85": (596, "00:16:11.814", True),
        "30c34c7b-ac2a-4ad8-9aa5-ef6b2876a29f": (597, "00:16:13.455", True),
        "9afa860b-47cd-4be3-84cc-9f0846027721": (1166, "00:35:12.890", True),
        "3bfc095a-7e8d-468c-8edd-6739a72a09d3": (1171, "00:35:15.811", True),
        "ef86f4d9-7acd-4ed0-a5ec-9129079e8fbe": (1178, "00:35:22.647", True),
    },
    3869519: {
        "e0fa9a26-b5d0-44f3-8437-a1957df501e0": (663, "00:13:11.605", True),
        "150d552a-3dcd-40d8-bb41-94b4368c1664": (2864, "00:20:10.348", True),
        "5a73190c-6e4f-47fd-a9f2-28e278609ea7": (2865, "00:20:10.348", True),
        "86cee835-f8b9-4cf9-80a0-1c2939dc6051": (2866, "00:20:13.048", False),
        "94ae6a2c-86f5-460f-8930-9a6046bf8736": (2867, "00:20:13.048", False),
        "015d7711-0a2b-4573-bf4c-baec765103d2": (2868, "00:20:20.278", True),
        "eaca0918-580f-407d-aaae-c3efd249f68c": (2869, "00:20:22.638", True),
    },
}


def raw(path):
    response = requests.get(BASE + path, timeout=120)
    response.raise_for_status()
    return response.json()


def main():
    print(json.dumps({"python": platform.python_version(), "packages": {
        name: version(name) for name in (
            "statsbombpy", "pytest", "pandas", "numpy", "requests", "requests-cache"
        )}}, sort_keys=True))
    matches = {m["match_id"]: m for m in list_supported_matches()}
    print(json.dumps({"supported_matches": len(matches)}))
    for mid, expected_counts in REFERENCES.items():
        events, frames = get_events(mid), get_frames(mid)
        actual_counts = (len(events), len(frames))
        joined = join_event_frames(mid, events, frames)
        event_ids = {e["id"] for e in events}
        frame_ids = {f["event_uuid"] for f in frames}
        by_frame_id = {f["event_uuid"]: f for f in frames}
        assert len(event_ids) == len(events) and len(frame_ids) == len(frames)
        assert frame_ids <= event_ids
        assert [r["event"] for r in joined] == events
        assert all(r["frame"] == by_frame_id.get(r["event"]["id"]) for r in joined)
        assert sum(r["frame"] is None for r in joined) == len(events) - len(frames)
        # Independent raw reference proves every nested value and source order,
        # not just counts. Only statsbombpy's explicit match context is added.
        for records, path in ((events, f"events/{mid}.json"),
                              (frames, f"three-sixty/{mid}.json")):
            reference = raw(path)
            expected = [dict(record, match_id=mid) for record in reference]
            assert records == expected, f"Source changed or values lost: {path}"
        before = deepcopy((events, frames))
        by_id = {r["event"]["id"]: r for r in joined}
        for uuid, (index, timestamp, has_frame) in EXAMPLES[mid].items():
            row = by_id[uuid]
            assert row["event"]["index"] == index
            assert row["event"]["timestamp"] == timestamp
            assert (row["frame"] is not None) == has_frame
        assert (events, frames) == before
        meta = matches[mid]
        print(json.dumps({
            "match_id": mid,
            "match": meta["home_team"]["home_team_name"] + " - " + meta["away_team"]["away_team_name"],
            "events": len(events), "frames": len(frame_ids),
            "joined": sum(r["frame"] is not None for r in joined),
            "missing_frames": sum(r["frame"] is None for r in joined),
            "step_1_1_counts_match": actual_counts == expected_counts,
            "example_uuids_checked": len(EXAMPLES[mid]),
            "all_values_and_order_match_pinned_source": True,
        }, sort_keys=True))
        assert actual_counts == expected_counts, f"Investigate changed counts for {mid}: {actual_counts}"
    print("PASS: both real matches; 14 cited UUIDs; joins, gaps and source values preserved")


if __name__ == "__main__":
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=NoAuthWarning)
        main()
