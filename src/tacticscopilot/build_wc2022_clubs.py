"""Build the offline club roster from Wikimedia and the pinned StatsBomb lineups."""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import json
import re
import unicodedata
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from . import mcp_tools
from .browse_catalogue import MATCHES_WITH_COMPLETE_SEQUENCES
from .wc2022_clubs import ROSTER_PATH, country_key

PAGE = "2022_FIFA_World_Cup_squads"
REVISION = 1384209849
USER_AGENT = "TacticsCopilot/1.0 (https://github.com/Hadi212-sketch/TacticsCopilot)"
# Reviewed name variants for the same national-team shirt number.
NAME_ALIASES = {
    7472: "Nicolas Nkoulou", 23830: "Sebas Méndez", 4354: "Phil Foden",
    8519: "Dayot Upamecano", 30519: "Mohammed Salisu", 124177: "Shojae Khalilzadeh",
    124175: "Hossein Kanaanizadegan", 5222: "Rouzbeh Cheshmi", 67700: "Badr Benoun",
    124909: "Mohammed Waad", 124490: "Ahmed Alaaeldin", 124488: "Hassan Al-Haydos",
    124512: "Musab Kheder", 150429: "Mostafa Meshaal", 5715: "Ali Al-Bulaihi",
    5191: "Mohammed Al-Breik", 56755: "Abdulellah Al-Malki", 51099: "Firas Al-Buraikan",
    51710: "Saud Abdulhamid", 51632: "Sami Al-Najei", 54144: "Nawaf Al-Abed",
    5188: "Hattan Bahebri", 51705: "Abdulrahman Al-Aboud", 54149: "Nawaf Al-Aqidi",
    5713: "Mohamed Kanno", 50494: "Yéremy Pino", 5721: "Dani Carvajal",
    16532: "Dani Olmo", 6347: "Ghailene Chaalali", 12352: "Matt Turner",
    9914: "Danny Ward", 22074: "Joe Morrell", 10932: "Jonny Williams",
}


class SquadParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.country = None
        self.row = None
        self.cell = None
        self.ignored = 0
        self.squads = defaultdict(dict)

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "h3":
            self.country = attrs.get("id", "").replace("_", " ")
        elif tag == "tr" and "nat-fs-player" in attrs.get("class", "").split():
            self.row = []
        elif self.row is not None and tag in {"th", "td"}:
            self.cell = []
        elif self.cell is not None and tag == "sup":
            self.ignored += 1

    def handle_data(self, data):
        if self.cell is not None and not self.ignored:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if self.cell is not None and tag == "sup":
            self.ignored -= 1
        elif self.cell is not None and tag in {"th", "td"}:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif self.row is not None and tag == "tr":
            number, _, name, *_, club = self.row
            number = int(number)
            country = country_key(self.country)
            if number in self.squads[country]:
                raise ValueError(f"Duplicate squad number: {country} {number}")
            self.squads[country][number] = dict(player=name.removesuffix(" (captain)"), club=club)
            self.row = None


def name_tokens(name):
    text = unicodedata.normalize("NFKD", name.casefold())
    return re.findall(r"[a-z0-9]+", "".join(c for c in text if not unicodedata.combining(c)))


def verify_name(player, source):
    roster = set(name_tokens(source))
    for name in (player["player_name"], player.get("player_nickname") or ""):
        candidate = set(name_tokens(name))
        if candidate and (candidate <= roster or roster <= candidate):
            return True
    return NAME_ALIASES.get(player["player_id"]) == source


def build():
    query = urlencode(dict(action="parse", oldid=REVISION, prop="text|revid",
                           format="json", formatversion=2))
    request = Request(f"https://en.wikipedia.org/w/api.php?{query}", headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:
        parsed = json.load(response)["parse"]
    if parsed["revid"] != REVISION or parsed["title"] != PAGE.replace("_", " "):
        raise ValueError("Unexpected Wikimedia source revision")
    parser = SquadParser()
    parser.feed(parsed["text"])
    squads = parser.squads
    if len(squads) != 32 or any(not 23 <= len(squad) <= 26 for squad in squads.values()):
        raise ValueError("Incomplete World Cup roster")
    observed, unmatched = set(), set()
    with ThreadPoolExecutor(max_workers=8) as pool:
        lineups = pool.map(mcp_tools._pinned_raw, (f"lineups/{mid}.json" for mid in MATCHES_WITH_COMPLETE_SEQUENCES))
        for match in lineups:
            for team in match:
                name = country_key(team["team_name"])
                for player in team["lineup"]:
                    pid, number = player["player_id"], player["jersey_number"]
                    observed.add(pid)
                    entry = squads.get(name, {}).get(number)
                    if not entry or not verify_name(player, entry["player"]) or entry.get("statsbomb_id", pid) != pid:
                        unmatched.add((name, number, pid, player["player_name"], player.get("player_nickname"),
                                       entry["player"] if entry else None))
                        continue
                    entry["statsbomb_id"] = pid
                    aliases = {name for name in (player["player_name"], player.get("player_nickname"))
                               if name and name != entry["player"]}
                    if aliases:
                        entry["statsbomb_aliases"] = sorted(aliases | set(entry.get("statsbomb_aliases", ())))
    if unmatched:
        raise ValueError("Unverified roster matches:\n" + "\n".join(map(str, sorted(unmatched))))
    unique = sum(len(squad) for squad in squads.values())
    result = dict(
        source="2022 FIFA World Cup official squad club affiliations (November 2022)",
        source_url=f"https://en.wikipedia.org/wiki/{PAGE}?oldid={REVISION}",
        statsbomb_revision=mcp_tools.REVISION,
        audited_matches=len(MATCHES_WITH_COMPLETE_SEQUENCES), verified_players=len(observed),
        squads={name: {number: squad[number] for number in sorted(squad)}
                for name, squad in sorted(squads.items())},
    )
    ROSTER_PATH.parent.mkdir(parents=True, exist_ok=True)
    with ROSTER_PATH.open("w", encoding="utf-8", newline="\n") as output:
        output.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(observed)}/{len(observed)} audited players across {result['audited_matches']} fixtures, "
          f"{unique} squad entries across {len(squads)} countries.")


if __name__ == "__main__":
    build()
