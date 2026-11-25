"""Read-only local orchestration; football calculations remain in audited modules.

Only allowlisted summaries cross the MCP boundary. Source records and PNG bytes
stay internal. Fetching official public source files is not model transmission.
"""

from collections import OrderedDict
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
from threading import RLock
from uuid import UUID

import requests

from tacticscopilot import data, selection, spatial, storyboard
from tacticscopilot.evidence_view import build_evidence_view, EvidenceViewError, LIMITATIONS
from tacticscopilot.metrics import compute_panel_metrics

VERSION = "0.1-local-mcp.1"
REVISION = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"
BASE = f"https://raw.githubusercontent.com/statsbomb/open-data/{REVISION}/data/"
MAX_RESPONSE_BYTES = 65536
CACHE_MATCHES = 4
TOOL_NAMES = ("find_match", "find_transition_events", "get_360_frame",
              "compute_tactical_metrics", "render_tactical_storyboard")
SCOPE = {
    "source": "StatsBomb Open Data", "dataset_revision": REVISION,
    "export": "local_summary_only_no_image_or_player_coordinates",
    "external_AI_transfer_authorized": False, "benchmark_eligibility": "NOT_ASSESSED",
    "limitations": list(LIMITATIONS),
}


class ToolFailure(ValueError):
    """Safe fixed error code; no raw source or exception message is exported."""


def _digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def _pinned_raw(path):
    # Path is constructed internally from validated supported integer IDs only.
    response = requests.get(BASE + path, timeout=120)
    response.raise_for_status()
    return response.json()


def _integer(value, lower, upper):
    if type(value) is not int or not lower <= value <= upper:
        raise ToolFailure("INVALID_INPUT")


def _uuid(value):
    if not isinstance(value, str) or len(value) != 36:
        raise ToolFailure("INVALID_INPUT")
    try:
        if str(UUID(value)) != value:
            raise ValueError
    except ValueError:
        raise ToolFailure("INVALID_INPUT") from None


@dataclass(frozen=True)
class LocalFootballArtifacts:
    """HOST ONLY: copied source-bearing inputs, never an MCP response.

    Hashes describe canonical pinned JSON arrays, not raw HTTP response bytes.
    Nested records are private-operation copies; mutating them cannot change
    the service cache. Only authenticated_local_artifacts produces this view.
    """
    dataset_revision: str
    events_sha256: str
    frames_sha256: str
    events: tuple
    frames: tuple
    context: storyboard.SequenceContext | None


@dataclass(frozen=True)
class LocalMatchArtifacts:
    """Host-only match log and 360 records from the validated catalogue."""
    events: tuple
    frames: dict
    team_names: tuple[str, str]
    source: dict


def canonical_source_sha256(value):
    """Canonical-record hash AFTER pin comparison; never authentication alone."""
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


class FootballTools:
    """Lazy bounded per-process cache; serialises rendering and cache access.

    No I/O at construction/import. A match is discovered once per resident cache
    entry (LRU maximum four); failures are never cached as successful results.
    Restarting clears this orchestration cache. The MCP factory explicitly uses
    an in-memory HTTP cache. Returned summaries do not alias records.
    """

    def __init__(self):
        self._matches = None
        self._cache = OrderedDict()
        self._lock = RLock()

    def _metadata(self):
        if self._matches is None:
            matches = data.list_supported_matches()
            if (matches != _pinned_raw("matches/43/106.json") or len(matches) != 64
                    or len({m["match_id"] for m in matches}) != 64):
                raise ToolFailure("SOURCE_INTEGRITY")
            self._matches = {m["match_id"]: m for m in matches}
        return self._matches

    def _match(self, match_id):
        _integer(match_id, 1, 99999999)
        matches = self._metadata()
        if match_id not in matches:
            raise ToolFailure("UNKNOWN_MATCH")
        return matches[match_id]

    def _load(self, match_id):
        match = self._match(match_id)
        if match_id in self._cache:
            self._cache.move_to_end(match_id)
            return self._cache[match_id]
        events, frames = data.get_events(match_id), data.get_frames(match_id)
        for records, path in ((events, f"events/{match_id}.json"),
                              (frames, f"three-sixty/{match_id}.json")):
            if records != [dict(r, match_id=match_id) for r in _pinned_raw(path)]:
                raise ToolFailure("SOURCE_INTEGRITY")
        # Existing adapter detects duplicate/orphan/wrong-match records. No join
        # fallback; its copied joined rows are not retained by this service.
        data.join_event_frames(match_id, events, frames)
        discovery = selection.discover_semantic_candidates(match, events)
        entry = {
            "events": events, "frames": frames,
            "by_event": {e["id"]: e for e in events},
            "by_frame": {f["event_uuid"]: f for f in frames},
            "discovery": discovery,
            "candidates": {r["candidate_id"]: r for r in discovery["ledger"]
                           if r["semantic_status"] == "SEMANTIC_CANDIDATE"},
        }
        self._cache[match_id] = entry
        if len(self._cache) > CACHE_MATCHES:
            self._cache.popitem(last=False)
        return entry

    def authenticated_local_artifacts(self, match_id, *, event_uuids=None, candidate_id=None):
        """Bounded trusted-host access, NOT registered or reachable via invoke.

        Accept source identifiers only, never proposed records or trust pins.
        Recompare the entire resident source to the pinned official JSON before
        taking copies; a modified cache cannot bootstrap its own trust hashes.
        Reuse the original selector/screener to authenticate candidate context.
        """
        _integer(match_id, 1, 99999999)
        if (event_uuids is None) == (candidate_id is None):
            raise ToolFailure("INVALID_INPUT")
        if event_uuids is not None:
            if type(event_uuids) not in (list, tuple) or not 1 <= len(event_uuids) <= 3:
                raise ToolFailure("INVALID_INPUT")
            for uid in event_uuids: _uuid(uid)
            if len(set(event_uuids)) != len(event_uuids): raise ToolFailure("INVALID_INPUT")
        else:
            if not isinstance(candidate_id, str) or len(candidate_id) > 64:
                raise ToolFailure("INVALID_INPUT")
            parts = candidate_id.split(":")
            if len(parts) != 3 or parts[0] != str(match_id) or parts[1] not in ("1","2","3","4"):
                raise ToolFailure("INVALID_INPUT")
            _uuid(parts[2])
        with self._lock:
            entry = self._load(match_id)
            original_matches = _pinned_raw("matches/43/106.json")
            original_events = _pinned_raw(f"events/{match_id}.json")
            original_frames = _pinned_raw(f"three-sixty/{match_id}.json")
            if (list(self._metadata().values()) != original_matches
                    or entry["events"] != [dict(r, match_id=match_id) for r in original_events]
                    or entry["frames"] != [dict(r, match_id=match_id) for r in original_frames]):
                raise ToolFailure("SOURCE_INTEGRITY")
            # Use authoritative arrays, not independently mutable index aliases.
            events = {e["id"]: e for e in entry["events"]}
            frames = {f["event_uuid"]: f for f in entry["frames"]}
            data.join_event_frames(match_id, entry["events"], entry["frames"])
            context = None
            if candidate_id is not None:
                discovery = selection.discover_semantic_candidates(self._match(match_id), entry["events"])
                candidate = next((r for r in discovery["ledger"] if r["candidate_id"] == candidate_id
                                  and r["semantic_status"] == "SEMANTIC_CANDIDATE"), None)
                if candidate is None: raise ToolFailure("CANDIDATE_NOT_FOUND")
                event_uuids = tuple(candidate[label]["id"] for label in ("T0", "T1", "T2"))
                strict = spatial.screen_spatial_candidate(match_id, candidate, entry["events"], entry["frames"])
                context = storyboard.SequenceContext(candidate_id, REVISION, strict["status"], "NOT_SUPPLIED",
                    tuple(sorted(set(candidate["reasons"] + strict["reasons"]))))
            if any(uid not in events for uid in event_uuids):
                raise ToolFailure("EVENT_NOT_FOUND")
            return LocalFootballArtifacts(REVISION, canonical_source_sha256(original_events),
                canonical_source_sha256(original_frames),
                tuple(deepcopy(events[uid]) for uid in event_uuids),
                tuple(deepcopy(frames.get(uid)) for uid in event_uuids), context)

    def authenticated_match_log(self, match_id):
        """Retrieve a private pinned log without creating a sequence or MCP tool."""
        with self._lock:
            match = self._match(match_id)
            matches = _pinned_raw('matches/43/106.json')
            pinned_match = next((row for row in matches if row['match_id'] == match_id), None)
            if match != pinned_match:
                raise ToolFailure('SOURCE_INTEGRITY')
            events = _pinned_raw(f'events/{match_id}.json')
            try:
                frames = _pinned_raw(f'three-sixty/{match_id}.json')
            except requests.HTTPError as exc:
                if exc.response is None or exc.response.status_code != 404:
                    raise
                frames = []
            scoped_events = [dict(event, match_id=match_id) for event in events]
            scoped_frames = [dict(frame, match_id=match_id) for frame in frames]
            data.join_event_frames(match_id, scoped_events, scoped_frames)
            return LocalMatchArtifacts(
                tuple(scoped_events), {frame['event_uuid']: frame for frame in scoped_frames},
                (match['home_team']['home_team_name'], match['away_team']['away_team_name']),
                dict(dataset_revision=REVISION, events_canonical_sha256=canonical_source_sha256(events),
                     frames_canonical_sha256=canonical_source_sha256(frames) if frames else None),
            )

    def find_match(self, query="", match_id=None, limit=10, offset=0):
        _integer(limit, 1, 20); _integer(offset, 0, 64)
        if not isinstance(query, str) or len(query) > 80:
            raise ToolFailure("INVALID_INPUT")
        matches = ([self._match(match_id)] if match_id is not None else
                   sorted(self._metadata().values(), key=lambda m: m["match_id"]))
        rows = []
        for m in matches:
            home, away = m["home_team"], m["away_team"]
            if query.casefold() not in (home["home_team_name"] + " " + away["away_team_name"]).casefold():
                continue
            rows.append({"match_id": m["match_id"], "match_date": m["match_date"],
                "competition": {k: m["competition"][k] for k in ("competition_id", "competition_name", "country_name") if k in m["competition"]},
                "season": {k: m["season"][k] for k in ("season_id", "season_name") if k in m["season"]},
                "stage": {k: m["competition_stage"][k] for k in ("id", "name")},
                "home_team": {"id": home["home_team_id"], "name": home["home_team_name"]},
                "away_team": {"id": away["away_team_id"], "name": away["away_team_name"]}})
        return self._page("matches", rows, offset, limit)

    @staticmethod
    def _page(key, rows, offset, limit):
        end = min(offset + limit, len(rows))
        return {key: rows[offset:end], "total": len(rows), "offset": offset,
                "next_offset": end if end < len(rows) else None}

    @staticmethod
    def _reference(event):
        return {k: event[k] for k in ("match_id", "index", "period", "timestamp")} | {
            "event_uuid": event["id"]}

    def find_transition_events(self, match_id, limit=10, offset=0):
        _integer(limit, 1, 20); _integer(offset, 0, 10000)
        entry = self._load(match_id)
        rows = []
        for candidate in entry["candidates"].values():
            panels = {label: self._reference(entry["by_event"][candidate[label]["id"]])
                      for label in ("T0", "T1", "T2")}
            availability = {label: ref["event_uuid"] in entry["by_frame"]
                            for label, ref in panels.items()}
            rows.append({"candidate_id": candidate["candidate_id"],
                "semantic_status": candidate["semantic_status"], "reasons": candidate["reasons"],
                "panels": panels, "selected_frame_availability": availability,
                "all_selected_frames_available": all(availability.values()),
                "spatial_status": "NOT_ASSESSED", "benchmark_eligibility": "NOT_ASSESSED"})
        result = self._page("candidates", rows, offset, limit)
        result.update(match_id=match_id, selector_version=entry["discovery"]["selector_version"],
                      discovery_summary=selection.summarize_discovery(entry["discovery"]))
        return result

    def _view(self, match_id, event_uuid):
        _uuid(event_uuid)
        entry = self._load(match_id)
        if event_uuid not in entry["by_event"]:
            raise ToolFailure("EVENT_NOT_FOUND")
        return build_evidence_view(match_id, entry["by_event"][event_uuid],
                                   entry["by_frame"].get(event_uuid))

    def get_360_frame(self, match_id, event_uuid):
        view = self._view(match_id, event_uuid)
        payload = view.to_observed_payload()
        # Deliberately stricter than EvidenceView's Python payload: MCP exports
        # no player/polygon coordinates, only counts and scoped row references.
        return {"source": payload["source"], "view_version": payload["view_version"],
                "observed_player_count": len(view.observed_players),
                "observed_defending_outfield_count": len(view.observed_defending_outfield),
                "actor_observed_row": payload["actor_observed_row"],
                "actor_correspondence": view.actor_correspondence,
                "excluded_count": len(view.excluded_rows), "exclusion_counts": view.exclusion_counts,
                "excluded_source_rows": payload["excluded_source_rows"],
                "source_issues": payload["source_issues"],
                "source_review_required": bool(view.issues), "coordinates_exported": False}

    def compute_tactical_metrics(self, match_id, event_uuid):
        return compute_panel_metrics(self._view(match_id, event_uuid))

    def render_tactical_storyboard(self, match_id, candidate_id):
        if not isinstance(candidate_id, str) or len(candidate_id) > 64:
            raise ToolFailure("INVALID_INPUT")
        parts = candidate_id.split(":")
        if len(parts) != 3 or parts[0] != str(match_id) or parts[1] not in ("1", "2", "3", "4"):
            raise ToolFailure("INVALID_INPUT")
        _uuid(parts[2])
        entry = self._load(match_id)
        candidate = entry["candidates"].get(candidate_id)
        if candidate is None:
            raise ToolFailure("CANDIDATE_NOT_FOUND")
        views = [self._view(match_id, candidate[k]["id"]) for k in ("T0", "T1", "T2")]
        metrics = [compute_panel_metrics(v) for v in views]
        strict = spatial.screen_spatial_candidate(match_id, candidate, entry["events"], entry["frames"])
        context = storyboard.SequenceContext(candidate_id, REVISION, strict["status"], "NOT_SUPPLIED",
                    tuple(sorted(set(candidate["reasons"] + strict["reasons"]))))
        image = storyboard.render_storyboard(views, metrics, context=context)
        return {"candidate_id": candidate_id, "rendered_locally": True,
                "image_exported": False, "image_dimensions": image.provenance["canvas_pixels"],
                "png_sha256": sha256(image.png).hexdigest(), "renderer_version": storyboard.VERSION,
                "ordered_panels": [{"label": label, "source": m["source"],
                    "observed_source_rows": [p.source_row_index for p in v.observed_players],
                    "excluded_source_rows": [{"source_row_index": p.source_row_index,
                                              "reasons": list(p.reasons)} for p in v.excluded_rows],
                    "metric_digest": _digest(m), "source_issue_codes": m["source_issue_codes"]}
                    for label, v, m in zip(("T0", "T1", "T2"), views, metrics)],
                "prior_strict_screen": {"status": strict["status"], "reasons": strict["reasons"]},
                "hypothetical_panel_local_policy": "NOT_APPLIED",
                "warnings": list(image.warnings)}

    def invoke(self, name, arguments):
        """One safe response boundary, also useful to authorized local Python clients."""
        errors = None
        try:
            if name not in TOOL_NAMES or not isinstance(arguments, dict):
                raise ToolFailure("INVALID_INPUT")
            with self._lock:
                result = getattr(self, name)(**arguments)
            payload = {"ok": True, "tool_version": VERSION, "scope": deepcopy(SCOPE), "result": result}
            encoded = json.dumps(payload, allow_nan=False, sort_keys=True)
            if len(encoded.encode()) > MAX_RESPONSE_BYTES:
                raise ToolFailure("OUTPUT_LIMIT")
            # Deep JSON copy prevents result/cache aliases and enforces JSON types.
            return json.loads(encoded)
        except ToolFailure as exc:
            errors = str(exc)
        except EvidenceViewError as exc:
            errors = "FRAME_MISSING" if exc.code == "FRAME_MISSING" else "SOURCE_INTEGRITY"
        except storyboard.StoryboardInputError:
            errors = "STORYBOARD_INPUT_UNAVAILABLE"
        except (data.DataAccessError, requests.RequestException):
            errors = "SOURCE_UNAVAILABLE"
        except Exception:
            errors = "SOURCE_INTEGRITY"
        return {"ok": False, "tool_version": VERSION, "scope": deepcopy(SCOPE),
                "error": {"code": errors, "message": "Request failed; no substitute evidence returned."}}
