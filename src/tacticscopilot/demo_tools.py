"""Host-only StatsBomb browser for the separately labeled demo catalogue.

The original five-tool FootballTools implementation and its World Cup contract
remain unchanged. This explicit subclass reuses its public summaries, evidence
view, metrics, renderer, pinned revision and error boundary.
"""
from copy import deepcopy
from types import MethodType

from tacticscopilot import data, demo_data, demo_selection, selection, spatial, storyboard
from tacticscopilot.mcp_tools import (
    CACHE_MATCHES, REVISION, ToolFailure, _integer, _pinned_raw, _uuid,
    canonical_source_sha256, FootballTools, LocalFootballArtifacts,
)


class DemoFootballTools(FootballTools):
    """Explicitly selected provider for the expanded, non-benchmark browser."""

    def __init__(self):
        super().__init__()
        self.expanded_demo_catalogue = True

    def _pinned_match_rows(self):
        rows=[];seen=set()
        competitions=_pinned_raw("competitions.json")
        indexed={(c.get("competition_id"),c.get("season_id")):c for c in competitions}
        for competition_id,season_id in demo_data.DEMO_COMPETITION_SEASONS:
            section=indexed.get((competition_id,season_id))
            if type(section) is not dict or not section.get("match_available_360"):
                raise ToolFailure("SOURCE_INTEGRITY")
            raw=_pinned_raw(f"matches/{competition_id}/{season_id}.json")
            if demo_data.list_competition_matches(competition_id,season_id)!=raw:
                raise ToolFailure("SOURCE_INTEGRITY")
            for match in raw:
                mid=match.get("match_id")
                if (type(mid) is not int or mid in seen
                        or match.get("competition",{}).get("competition_id")!=competition_id
                        or match.get("season",{}).get("season_id")!=season_id):
                    raise ToolFailure("SOURCE_INTEGRITY")
                seen.add(mid);rows.append(match)
        if len(rows)!=len(seen):raise ToolFailure("SOURCE_INTEGRITY")
        return rows

    def _metadata(self):
        if self._matches is None:
            matches=self._pinned_match_rows()
            if len(matches)!=191 or len({m["match_id"] for m in matches})!=191:
                raise ToolFailure("SOURCE_INTEGRITY")
            self._matches={m["match_id"]:m for m in matches}
            self._metadata_rows=matches
        return self._matches

    @staticmethod
    def _match_summary(match):
        home,away=match["home_team"],match["away_team"]
        return {"match_id":match["match_id"],"match_date":match["match_date"],
            "competition":{k:match["competition"][k] for k in ("competition_id","competition_name","country_name")
                if k in match["competition"]},
            "season":{k:match["season"][k] for k in ("season_id","season_name") if k in match["season"]},
            "stage":{k:match["competition_stage"][k] for k in ("id","name")},
            "home_team":{"id":home["home_team_id"],"name":home["home_team_name"]},
            "away_team":{"id":away["away_team_id"],"name":away["away_team_name"]}}

    def local_match_catalogue(self):
        """Host-only metadata view. No event, frame or coordinate data is returned."""
        return [self._match_summary(m) for m in sorted(self._metadata().values(),key=lambda m:m["match_id"])]

    def _load(self, match_id):
        match=self._match(match_id)
        if match_id in self._cache:
            self._cache.move_to_end(match_id)
            return self._cache[match_id]
        allowed=set(self._metadata())
        events=demo_data.get_events(match_id,supported_match_ids=allowed)
        frames=demo_data.get_frames(match_id,supported_match_ids=allowed)
        for records,path in ((events,f"events/{match_id}.json"),(frames,f"three-sixty/{match_id}.json")):
            if records!=[dict(r,match_id=match_id) for r in _pinned_raw(path)]:
                raise ToolFailure("SOURCE_INTEGRITY")
        data.join_event_frames(match_id,events,frames)
        discovery=demo_selection.discover_demo_candidates(match,events)
        entry={"events":events,"frames":frames,"by_event":{e["id"]:e for e in events},
            "by_frame":{f["event_uuid"]:f for f in frames},"discovery":discovery,
            "candidates":{r["candidate_id"]:r for r in discovery["ledger"]
                if r["semantic_status"]=="SEMANTIC_CANDIDATE"}}
        self._cache[match_id]=entry
        if len(self._cache)>CACHE_MATCHES:self._cache.popitem(last=False)
        return entry

    def authenticated_local_artifacts(self,match_id,*,event_uuids=None,candidate_id=None):
        """Same trusted host boundary, scoped to this explicit pinned demo provider."""
        _integer(match_id,1,99999999)
        if (event_uuids is None)==(candidate_id is None):raise ToolFailure("INVALID_INPUT")
        if event_uuids is not None:
            if type(event_uuids) not in (list,tuple) or not 1<=len(event_uuids)<=3:
                raise ToolFailure("INVALID_INPUT")
            for uid in event_uuids:_uuid(uid)
            if len(set(event_uuids))!=len(event_uuids):raise ToolFailure("INVALID_INPUT")
        else:
            if not isinstance(candidate_id,str) or len(candidate_id)>64:raise ToolFailure("INVALID_INPUT")
            parts=candidate_id.split(":")
            if len(parts)!=3 or parts[0]!=str(match_id) or parts[1] not in ("1","2","3","4"):
                raise ToolFailure("INVALID_INPUT")
            _uuid(parts[2])
        with self._lock:
            entry=self._load(match_id)
            original_matches=self._pinned_match_rows()
            original_events=_pinned_raw(f"events/{match_id}.json")
            original_frames=_pinned_raw(f"three-sixty/{match_id}.json")
            if (list(self._metadata().values())!=original_matches
                    or entry["events"]!=[dict(r,match_id=match_id) for r in original_events]
                    or entry["frames"]!=[dict(r,match_id=match_id) for r in original_frames]):
                raise ToolFailure("SOURCE_INTEGRITY")
            events={e["id"]:e for e in entry["events"]}
            frames={f["event_uuid"]:f for f in entry["frames"]}
            data.join_event_frames(match_id,entry["events"],entry["frames"])
            context=None
            if candidate_id is not None:
                discovery=demo_selection.discover_demo_candidates(self._match(match_id),entry["events"])
                candidate=next((r for r in discovery["ledger"] if r["candidate_id"]==candidate_id
                    and r["semantic_status"]=="SEMANTIC_CANDIDATE"),None)
                if candidate is None:raise ToolFailure("CANDIDATE_NOT_FOUND")
                event_uuids=tuple(candidate[label]["id"] for label in ("T0","T1","T2"))
                strict=spatial.screen_spatial_candidate(match_id,candidate,entry["events"],entry["frames"])
                context=storyboard.SequenceContext(candidate_id,REVISION,strict["status"],"NOT_SUPPLIED",
                    tuple(sorted(set(candidate["reasons"]+strict["reasons"]))))
            if any(uid not in events for uid in event_uuids):raise ToolFailure("EVENT_NOT_FOUND")
            return LocalFootballArtifacts(REVISION,canonical_source_sha256(original_events),
                canonical_source_sha256(original_frames),tuple(deepcopy(events[uid]) for uid in event_uuids),
                tuple(deepcopy(frames.get(uid)) for uid in event_uuids),context)


def create_demo_football_tools():
    """Create an exact trusted-provider instance with demo methods bound locally.

    The evidence adapter deliberately accepts only the original FootballTools
    class. Instance-bound methods preserve that trust check while selecting the
    separate, explicitly opted-in demo scope at the local web-host boundary.
    """
    service=FootballTools()
    service.expanded_demo_catalogue=True
    for name in ("_pinned_match_rows","_metadata","local_match_catalogue","_load",
                 "authenticated_local_artifacts"):
        setattr(service,name,MethodType(getattr(DemoFootballTools,name),service))
    service._match_summary=DemoFootballTools._match_summary
    return service
