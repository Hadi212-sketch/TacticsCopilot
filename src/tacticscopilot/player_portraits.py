"""Local-only portrait archive and resumable World Cup portrait sync."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
from html import unescape
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import unicodedata
from urllib.parse import unquote, urlsplit

import requests
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
ENV_ROOT = 'TACTICSCOPILOT_PORTRAIT_ROOT'
MANIFEST = 'portrait_manifest.json'
PORTRAIT_URL = '/api/media/portrait/'
MIME_TYPES = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp'}
SOURCE_TYPES = {**MIME_TYPES, '.tif': 'image/tiff', '.tiff': 'image/tiff'}
WIKIS = ('en', 'fr', 'es', 'de', 'ar')
COMMONS = 'commons.wikimedia.org'
USER_AGENT = ('TacticsCopilot/1.0 (Howest CTAI educational football demo; '
              'https://github.com/Hadi212-sketch/TacticsCopilot)')
FILENAME = re.compile(r'[a-z0-9][a-z0-9_-]{0,119}\.(?:jpe?g|png|webp)')
NON_PORTRAIT = re.compile(r'\b(flag|coat of arms|logo|icon|pictogram|silhouette|placeholder|kit|map|locator|signature)\b')
FOOTBALL = re.compile(r'association football|footballer|soccer player|footballeu|futbolista|fußballspieler|لاعب كرة قدم')
OPEN_LICENSE = re.compile(r'(?:CC BY(?:-SA)? (?:[1-4]\.0|2\.5)(?: [a-z]{2})?|CC0(?: 1\.0)?|Public domain|PDM(?: 1\.0)?)', re.I)
COUNTRY_NAMES = {
    'Argentina': 'argentin argentine', 'Australia': 'australian', 'Belgium': 'belgian',
    'Brazil': 'brazilian brasil', 'Cameroon': 'cameroon cameroonian', 'Canada': 'canadian',
    'Costa Rica': 'costa rican', 'Croatia': 'croatian', 'Denmark': 'danish',
    'Ecuador': 'ecuadorian', 'England': 'english', 'France': 'french', 'Germany': 'german',
    'Ghana': 'ghanaian', 'Iran': 'iranian persian', 'Japan': 'japanese',
    'Mexico': 'mexican', 'Morocco': 'moroccan', 'Netherlands': 'dutch',
    'Poland': 'polish', 'Portugal': 'portuguese', 'Qatar': 'qatari',
    'Saudi Arabia': 'saudi arabian', 'Senegal': 'senegalese', 'Serbia': 'serbian',
    'South Korea': 'korean korea republic republic of korea',
    'Spain': 'spanish', 'Switzerland': 'swiss', 'Tunisia': 'tunisian',
    'United States': 'american usa united states of america', 'Uruguay': 'uruguayan',
    'Wales': 'welsh',
}
COUNTRY_ALIASES = {
    'Costa Rica': ('costa rican',), 'South Korea': ('south korean', 'korea republic', 'republic of korea', 'korea, south'),
    'United States': ('american', 'usa', 'united states of america'),
}
SQUAD_ROW = re.compile(r'^\{\{nat fs g player\|no=(\d+)\|pos=\w+\|name=\[\[([^\]|]+)', re.M)
KNOWN_NAMES = {
    'Dayotchanculle Upamecano': 'Dayot Upamecano', 'Philip Foden': 'Phil Foden',
    'Kylian Mbappé Lottin': 'Kylian Mbappé', 'Marcos Javier Acuña': 'Marcos Acuña',
    'Neymar da Silva Santos Júnior': 'Neymar',
}


def normalize_name(name):
    decomposed = unicodedata.normalize('NFKD', name.lower())
    folded = ''.join(char for char in decomposed if not unicodedata.category(char).startswith('M'))
    return ' '.join(re.findall(r'[^\W_]+', folded))


def name_candidates(name, nickname=None):
    return tuple(dict.fromkeys(candidate for candidate in
                               (nickname, KNOWN_NAMES.get(name), name) if candidate))


def storage_root(root=None):
    return Path(root or os.environ.get(ENV_ROOT) or ROOT / '.local_media' / 'portraits')


def portrait_path(root, filename):
    if not isinstance(filename, str) or not FILENAME.fullmatch(filename):
        return None
    try:
        root = root.absolute()
        if root != root.resolve():
            return None
        entry = root / filename
        path = entry.resolve(strict=True)
        # Refuse both symlinks and directory junctions as image entries.
        return path if entry == path and path.is_file() else None
    except (OSError, RuntimeError):
        return None


def read_manifest(root):
    try:
        path = root / MANIFEST
        if path.absolute() != path.resolve():
            return {}
        data = json.loads(path.read_text(encoding='utf-8'))
        return {key: row for key, row in data.items() if isinstance(row, dict)} if isinstance(data, dict) else {}
    except (OSError, RuntimeError, ValueError):
        return {}


def public_manifest(root):
    return {name: PORTRAIT_URL + row['file'] for name, row in read_manifest(root).items()
            if name == normalize_name(name) and portrait_path(root, row.get('file'))}


def write_atomic(path, contents):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temporary = Path(tmp.name)
        try:
            tmp.write(contents)
            tmp.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def embedded_portraits():
    # Inspect only small pieces of the archive records. Never materialize index.html
    # or capture the embedded image data.
    pattern = (r'^\s*"players"\s*:\s*\{|</script>|^\s*"\d+"\s*:\s*\{|'
               r'"name"\s*:\s*"(?:[^"\\]|\\.)*"|"jpeg"\s*:\s*"[A-Za-z0-9/]')
    output = subprocess.check_output(['rg', '-n', '-o', pattern, str(ROOT / 'src/tacticscopilot/web_assets/index.html')],
                                     encoding='utf-8')
    rows = defaultdict(list)
    active = False
    for match in output.splitlines():
        line, part = match.split(':', 1)
        part = part.strip()
        if part.startswith('"players"'):
            active = True
            continue
        if active and part == '</script>':
            break
        if active:
            rows[line].append(part)
    return {(int(parts[0].split('"')[1]), json.loads(next(part.split(':', 1)[1]
             for part in parts if part.startswith('"name"')))) for parts in rows.values()
            if re.match(r'"\d+"', parts[0]) and any(part.startswith('"jpeg"') for part in parts)}


def audit_players(*, lineups_root=None, with_lineups=False):
    """Project every audited match through the same Key Match Moments builder."""
    from .browse_catalogue import MATCHES_WITH_COMPLETE_SEQUENCES
    from .match_browser import build_overview
    from .mcp_tools import _pinned_raw

    def load(mid):
        overview = build_overview(mid, _pinned_raw(f'events/{mid}.json'), (), ())
        lineups = []
        if with_lineups:
            local = lineups_root / f'{mid}.json' if lineups_root else None
            lineups = json.loads(local.read_bytes()) if local and local.is_file() else _pinned_raw(f'lineups/{mid}.json')
        return overview, lineups

    matches = MATCHES_WITH_COMPLETE_SEQUENCES
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(load, matches))
    archive = embedded_portraits()
    players, by_match, categories = {}, {}, Counter()
    for mid, (overview, lineups) in zip(matches, results):
        categories.update(overview['counts'])
        roster = {p['player_id']: (p.get('player_nickname'), side['team_name'], p.get('jersey_number'))
                  for side in lineups for p in side['lineup']}
        match_names = by_match[mid] = set()
        for row in overview['moments']:
            if not row['player']:
                continue
            pid, name = row['player']['id'], row['player']['name']
            nickname, team, shirt = roster.get(pid, (None, row['team']['name'], None))
            match_names.add(name)
            prior = players.get(name, {})
            players[name] = dict(name=name, team=team, jersey_number=shirt or prior.get('jersey_number'),
                                 nickname=nickname or prior.get('nickname'), embedded=(pid, name) in archive)
    return players, by_match, categories


class Wikimedia:
    """Serialize requests and back off when the Wikimedia API asks us to."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers['User-Agent'] = USER_AGENT
        self.next_request = 0

    def get(self, url, **kwargs):
        for attempt in range(3):
            time.sleep(max(0, self.next_request - time.monotonic()))
            try:
                response = self.session.get(url, timeout=18, **kwargs)
            except requests.RequestException:
                self.next_request = time.monotonic() + 5 * (2 ** attempt)
                continue
            self.next_request = time.monotonic() + 0.25
            if response.status_code not in (429, 503):
                return response
            delay = response.headers.get('Retry-After', '')
            try:
                seconds = int(delay) if delay.isdecimal() else (
                    parsedate_to_datetime(delay) - datetime.now(timezone.utc)).total_seconds()
            except (ValueError, TypeError):
                seconds = 5 * (2 ** attempt)
            self.next_request = time.monotonic() + max(seconds, 5)
        return None

    def query(self, host, **params):
        response = self.get(f'https://{host}/w/api.php', params=dict(
            action='query', format='json', formatversion=2, maxlag=5, **params))
        if response is not None and response.ok:
            try:
                payload = response.json()
                if payload.get('error', {}).get('code') == 'maxlag':
                    self.next_request = max(self.next_request, time.monotonic() + 5)
                return payload.get('query', {})
            except ValueError:
                pass
        return {}


def plain(text):
    return ' '.join(unescape(re.sub(r'<[^>]*>', ' ', text)).split())


def country_terms(team):
    return (team, *COUNTRY_ALIASES.get(team, COUNTRY_NAMES.get(team, '').split()))


def same_country(team, text):
    text = f' {normalize_name(text)} '
    return any(f' {normalize_name(term)} ' in text for term in country_terms(team))


def viable_filename(title):
    stem = title.removeprefix('File:')
    return Path(stem).suffix.lower() in SOURCE_TYPES and not NON_PORTRAIT.search(normalize_name(stem))


def licensed_photo(title, info):
    mime = info.get('mime')
    if (not viable_filename(title) or mime not in SOURCE_TYPES.values()
            or info.get('thumbmime', mime) not in MIME_TYPES.values()):
        return None
    metadata = info.get('extmetadata', {})

    def value(key):
        return plain(metadata.get(key, {}).get('value', ''))

    license_name = value('LicenseShortName')
    if value('NonFree').lower() not in ('', 'false', '0', 'no') or not OPEN_LICENSE.fullmatch(license_name):
        return None
    source, thumb = info.get('descriptionurl', ''), info.get('thumburl', '')
    if (urlsplit(source).hostname != COMMONS or urlsplit(source).scheme != 'https'
            or urlsplit(thumb).hostname not in ('upload.wikimedia.org', 'thumb.wikimedia.org')
            or urlsplit(thumb).scheme != 'https'):
        return None
    attribution = value('Artist')
    if not attribution and license_name.upper().startswith('CC BY'):
        return None
    return dict(source_url=source, license=license_name, attribution=attribution or 'See source file',
                thumbnail=thumb)


def batches(values, size):
    values = list(values)
    for offset in range(0, len(values), size):
        yield values[offset:offset + size]


def biography_matches(page, player):
    if page.get('ns') != 0 or 'missing' in page or 'disambiguation' in page.get('pageprops', {}):
        return False
    title = page['title'].split(' (', 1)[0]
    aliases = name_candidates(player['name'], player.get('nickname'))
    titles = {normalize_name(alias) for alias in aliases}
    extract = page.get('extract', '').split('\n', 1)[0]
    # Exact title, or a shorter article title with an exact lineup surname and
    # other name token corroborated by the article's introduction.
    headline = normalize_name(title)
    if headline not in titles:
        full_name = normalize_name(player['name']).split()
        intro = normalize_name(extract).split()
        if len(full_name) < 2 or full_name[-1] not in headline.split() or not set(full_name) <= set(intro):
            return False
    return football_bio(page, player['team'])


def football_bio(page, team):
    bio = ' '.join(page.get('terms', {}).get('description', []) + [page.get('extract', '').split('\n', 1)[0]])
    return bool(FOOTBALL.search(bio.lower()) and same_country(team, bio))


def wiki_details(wiki, host, *, langlinks=False, **selection):
    props = 'pageimages|pageterms|extracts|pageprops'
    if langlinks:
        props += '|langlinks'
        selection['lllimit'] = 'max'
    return wiki.query(host, redirects=1, prop=props,
                      piprop='thumbnail|name', pithumbsize=250, pilicense='free',
                      wbptterms='description', exintro=1, explaintext=1, exlimit='max',
                      **selection)


def wiki_pages(wiki, host, **selection):
    return wiki_details(wiki, host, **selection).get('pages', [])


def query_title(query, title):
    for field in ('normalized', 'redirects'):
        renames = {row['from']: row['to'] for row in query.get(field, [])}
        title = renames.get(title, title)
    return title


def commons_info(wiki, files):
    photos = {}
    for group in batches(dict.fromkeys(files), 15):
        query = wiki.query(COMMONS, titles='|'.join(group), redirects=1, prop='imageinfo',
                           iiprop='url|mime|thumbmime|extmetadata', iiurlwidth=250,
                           iiextmetadatafilter='LicenseShortName|UsageTerms|Artist|NonFree')
        for page in query.get('pages', []):
            info = page.get('imageinfo', [])
            if info and (photo := licensed_photo(page['title'], info[0])):
                photos[page['title']] = photo
        for title in group:
            canonical = query_title(query, title)
            if canonical in photos:
                photos[title] = photos[canonical]
    return photos


def index_pages(wiki, players):
    by_alias = defaultdict(list)
    for key, player in players.items():
        for alias in name_candidates(player['name'], player.get('nickname')):
            by_alias[alias].append(key)
    found = {}
    for group in batches(by_alias, 18):
        for page in wiki_pages(wiki, 'en.wikipedia.org', titles='|'.join(group)):
            if not viable_filename(page.get('pageimage', '')):
                continue
            for key, player in players.items():
                if key not in found and biography_matches(page, player):
                    found[key] = ('File:' + page['pageimage'], page['title'])
    return found


def squad_titles(wikitext):
    squads = {}
    for team, section in re.findall(r'^===\s*([^=\n]+?)\s*===\s*\n(.*?)(?=^==|\Z)', wikitext, re.M | re.S):
        for number, title in SQUAD_ROW.findall(section):
            squads.setdefault((normalize_name(team), int(number)), set()).add(title)
    return {key: next(iter(titles)) for key, titles in squads.items() if len(titles) == 1}


def tournament_leads(wiki, players):
    """Confirm tournament squad identities by national team and shirt number."""
    if not any(player.get('jersey_number') for player in players.values()):
        return {}
    response = wiki.get('https://en.wikipedia.org/w/api.php', params=dict(
        action='parse', page='2022 FIFA World Cup squads', prop='wikitext',
        format='json', formatversion=2, maxlag=5))
    if response is None or not response.ok:
        return {}
    try:
        squads = squad_titles(response.json().get('parse', {}).get('wikitext', ''))
    except ValueError:
        return {}
    by_title = {}
    for name, player in players.items():
        key = normalize_name(player['team']), player.get('jersey_number')
        if title := squads.get(key):
            by_title[title] = name
    leads = {}
    alternate = defaultdict(dict)
    for group in batches(by_title, 16):
        query = wiki_details(wiki, 'en.wikipedia.org', titles='|'.join(group), langlinks=True)
        match = {query_title(query, title): by_title[title] for title in group}
        for page in query.get('pages', []):
            title = page['title']
            name = match.get(title)
            if not name or not football_bio(page, players[name]['team']):
                continue
            if viable_filename(file := page.get('pageimage', '')):
                leads[name] = ('File:' + file, title)
            else:
                for link in page.get('langlinks', []):
                    if link['lang'] in WIKIS[1:]:
                        alternate[link['lang']][link['title']] = name
    for lang, titles in alternate.items():
        for group in batches(titles, 25):
            query = wiki.query(f'{lang}.wikipedia.org', titles='|'.join(group), redirects=1,
                               prop='pageimages', piprop='name', pilicense='free')
            match = {query_title(query, title): titles[title] for title in group}
            for page in query.get('pages', []):
                name = match.get(page['title'])
                if name and name not in leads and viable_filename(file := page.get('pageimage', '')):
                    leads[name] = ('File:' + file, page['title'])
    return leads


def wikidata_index(wiki, players, identity_index):
    """Optional reviewed name/country crosswalk to batch-resolve Wikidata leads."""
    aliases = defaultdict(set)
    for key, player in players.items():
        for alias in name_candidates(player['name'], player.get('nickname')):
            aliases[normalize_name(alias)].add(key)
    matches = defaultdict(set)
    with identity_index.open(encoding='utf-8-sig', newline='') as source:
        for row in csv.DictReader(source):
            qid = row['key_wikidata']
            if row['type'] != 'player' or not re.fullmatch(r'Q[1-9]\d*', qid):
                continue
            keys = aliases[normalize_name(row['name'])] | aliases[normalize_name(row['full_name'])]
            for key in keys:
                if same_country(players[key]['team'], row['nationality']):
                    matches[key].add(qid)
    ids = {qid: key for key, qids in matches.items() if len(qids) == 1 for qid in qids}
    found = {}
    for group in batches(ids, 40):
        response = wiki.get('https://www.wikidata.org/w/api.php', params=dict(
            action='wbgetentities', ids='|'.join(group), props='claims|sitelinks',
            sitefilter='|'.join(lang + 'wiki' for lang in WIKIS), format='json', maxlag=5))
        if response is None or not response.ok:
            continue
        for qid, entry in response.json().get('entities', {}).items():
            claims = entry.get('claims', {})

            def values(prop):
                return [claim['mainsnak']['datavalue']['value'] for claim in claims.get(prop, [])
                        if claim.get('rank') != 'deprecated' and 'datavalue' in claim['mainsnak']]

            if not any(occupation.get('id') == 'Q937857' for occupation in values('P106')):
                continue
            titles = {lang: site['title'] for lang in WIKIS if
                      (site := entry.get('sitelinks', {}).get(lang + 'wiki'))}
            files = [file for file in values('P18') if viable_filename(file)]
            if files:
                found[ids[qid]] = ('File:' + files[0], next(iter(titles.values()), qid))
            elif titles:
                for language, title in titles.items():
                    pages = wiki_pages(wiki, f'{language}.wikipedia.org', titles=title)
                    if pages and viable_filename(file := pages[0].get('pageimage', '')):
                        found[ids[qid]] = ('File:' + file, title)
                        break
    return found


def search_photo(wiki, player):
    alias = name_candidates(player['name'], player.get('nickname'))[0]
    search_terms = {'en': 'footballer', 'fr': 'football', 'es': 'fútbol',
                    'de': 'Fußball', 'ar': 'كرة قدم'}
    for language in WIKIS:
        host = f'{language}.wikipedia.org'
        for search in (f'"{alias}" {search_terms[language]}', f'{alias} "{player["team"]}" "World Cup"'):
            results = wiki.query(host, list='search', srsearch=search, srlimit=4, srnamespace=0).get('search', [])
            pages = wiki_pages(wiki, host, pageids='|'.join(str(row['pageid']) for row in results)) if results else []
            for page in pages:
                if not biography_matches(page, player):
                    continue
                file = 'File:' + page.get('pageimage', '')
                if viable_filename(file) and (photo := commons_info(wiki, [file]).get(file)):
                    return photo, page['title']
    # Commons filenames are less reliable than biographies. Require the name
    # plus corroborating team or Qatar tournament context in the file title.
    files = wiki.query(COMMONS, list='search', srnamespace=6, srlimit=10,
                       srsearch=f'"{alias}" "{player["team"]}" 2022 football').get('search', [])
    candidates = [(row['title'], normalize_name(row['title'])) for row in files if viable_filename(row['title'])]
    for file, title in candidates:
        if normalize_name(alias) not in title or not same_country(player['team'], title):
            continue
        if photo := commons_info(wiki, [file]).get(file):
            return photo, ''
    return None


def save_photo(wiki, root, manifest, name, photo, title):
    response = wiki.get(photo['thumbnail'])
    if response is None or not response.ok or len(response.content) > 5_000_000:
        return False
    try:
        with Image.open(BytesIO(response.content)) as source:
            if source.format not in ('JPEG', 'PNG', 'WEBP') or min(source.size) < 80:
                return False
            image = ImageOps.exif_transpose(source).convert('RGB')
            image.thumbnail((240, 360))
            output = BytesIO()
            image.save(output, 'JPEG', quality=85, optimize=True)
    except (OSError, ValueError, Image.DecompressionBombError):
        return False
    key = normalize_name(name)
    digest = sha256(output.getvalue()).hexdigest()[:12]
    slug = re.sub(r'[^a-z0-9]+', '-', key).strip('-')[:75] or 'portrait'
    filename = f'{slug}-{digest}.jpg'
    write_atomic(root / filename, output.getvalue())
    record = {field: photo[field] for field in ('source_url', 'license', 'attribution')}
    record.update(file=filename, wikipedia_title=title, fetched_at=datetime.now(timezone.utc).isoformat())
    manifest[key] = manifest[name] = record
    write_atomic(root / MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=2).encode('utf-8'))
    return True


def fetch_missing_portraits(players, root=None, *, wiki=None, identity_index=None, search=True):
    root = storage_root(root)
    if root.absolute() != root.resolve():
        raise ValueError('Portrait cache must use a directory without symbolic links or junctions')
    root.mkdir(parents=True, exist_ok=True)
    manifest = read_manifest(root)
    wiki = wiki or Wikimedia()
    pending = {name: player for name, player in players.items()
               if not player['embedded'] and not portrait_path(root, manifest.get(normalize_name(name), {}).get('file'))}
    if not pending:
        return set()

    def save_leads(leads):
        for group in batches(leads, 15):
            photos = commons_info(wiki, (leads[name][0] for name in group))
            for name in group:
                file, title = leads[name]
                if file in photos and save_photo(wiki, root, manifest, name, photos[file], title):
                    del pending[name]

    if identity_index:
        save_leads(wikidata_index(wiki, pending, identity_index))
        print(f'After Wikidata bulk lookup: {len(pending)} pending', flush=True)
    save_leads(index_pages(wiki, pending))
    print(f'After Wikipedia bulk lookup: {len(pending)} pending', flush=True)
    if pending:
        save_leads(tournament_leads(wiki, pending))
        print(f'After tournament squad lookup: {len(pending)} pending', flush=True)
    if search:
        for index, (name, player) in enumerate(list(pending.items()), start=1):
            result = search_photo(wiki, player)
            if result and save_photo(wiki, root, manifest, name, *result):
                del pending[name]
            if index % 10 == 0:
                print(f'Individual search progress: {index} checked, {len(pending)} pending', flush=True)
    return set(pending)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit', action='store_true', help='Report coverage without writing photos or a manifest')
    parser.add_argument('--root', type=Path, help=f'Local portrait directory (or set {ENV_ROOT})')
    parser.add_argument('--lineups-root', type=Path, help='Optional directory of pinned StatsBomb lineup JSONs')
    parser.add_argument('--identity-index', type=Path, help='Optional Reep-format name/country to Wikidata CSV')
    parser.add_argument('--bulk-only', action='store_true', help='Skip individual searches after bulk lookup')
    parser.add_argument('--names', nargs='+', help='Only fetch the listed exact StatsBomb names')
    args = parser.parse_args()
    root = storage_root(args.root)
    players, matches, categories = audit_players(lineups_root=args.lineups_root, with_lineups=not args.audit)
    embedded = {name for name, row in players.items() if row['embedded']}
    print(json.dumps(dict(matches=len(matches), total_unique_players=len(players), already_covered=len(embedded),
                          missing_count=len(players) - len(embedded), categories=categories)), flush=True)
    if not args.audit:
        selected = {name: players[name] for name in args.names} if args.names else players
        fetch_missing_portraits(selected, root, identity_index=args.identity_index, search=not args.bulk_only)
    cached = public_manifest(root)
    local = {name for name in players if name not in embedded and normalize_name(name) in cached}
    covered = embedded | local
    print(json.dumps(dict(newly_local=len(local), remaining=sorted(set(players) - covered),
                          spot_checks={mid: dict(total=len(matches[mid]), embedded=len(matches[mid] & embedded),
                                                 local=len(matches[mid] & local),
                                                 remaining=sorted(matches[mid] - covered))
                                       for mid in (3869354, 3869685, 3869117, 3857259)}),
                     ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
