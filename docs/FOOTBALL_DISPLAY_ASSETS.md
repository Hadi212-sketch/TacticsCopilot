# Football branding and catalogue verification

**Final submission scope.** The audit below describes the earlier private
preview. Task 8 removed the 29 API-SPORTS and FotMob player portraits with
unconfirmed reuse rights from the embedded display manifest. Those players use
the initials fallback. The remaining credited portraits, competition and team
artwork, and generated coach illustration are still embedded in the interface.

## Local World Cup portraits

The Key Match Moments list and detail card prefer an embedded portrait with an
exact StatsBomb identity match. Other players can use licensed Wikimedia
portraits in the ignored `.local_media/portraits/` cache. Without a cached
image, or if it fails to load, the card shows initials.

From the repository root with Ripgrep available, run:

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -m tacticscopilot.player_portraits --audit
.\.venv\Scripts\python.exe -m tacticscopilot.player_portraits
```

The audit reads the 52 pinned StatsBomb event files and reports coverage across
all eight categories. The sync also reads the corresponding lineups for
nicknames and can resume using the local manifest. Use `--names` to retry
specific StatsBomb names, or `--lineups-root` to reuse local lineup JSON files.
An optional `--identity-index` argument accepts a Reep CSV to batch-check
Wikidata identities by name and country before searching Wikipedia.
The sync also checks the published tournament squad by national team and shirt
number when a player's lineup name differs from the Wikipedia article title.

`portrait_manifest.json` records each thumbnail's Commons file link, license,
attribution and lookup title. The website uses same-origin image URLs and does
not contact Wikimedia during browsing. The portrait cache stays on the machine
where the sync ran, outside Git and the submission archive.

This local presentation pass builds on Hamza's checkout at
`edd768e0a4e7c45ed78f3e97cc2546dbd57dd807`. The branded fixture picker,
scoreboards and incident cards use the existing catalogue and events.
Presentation metadata is bundled locally and does not enter tactical
calculations or model inputs.

## Competition coverage

| Competition | Seasons in the catalogue | Fixtures | Scoreboard design | Mark shown |
|---|---|---:|---|---|
| La Liga | 2020/2021 | 32 | Red and coral geometry | [Coral LaLiga mark](https://commons.wikimedia.org/wiki/File:LaLiga_2023_Vertical_Logo.svg) in the picker and scoreboard |
| Ligue 1 | 2021/2022, 2022/2023 | 53 | Navy and lime diagonals | [Ligue 1 Uber Eats mark](https://commons.wikimedia.org/wiki/File:Ligue_1_Uber_Eats_logo.svg) |
| Bundesliga | 2023/2024 | 30 | Red and white stadium geometry | User-supplied red striker badge for the local preview |
| FIFA World Cup Qatar 2022 | 2022 | 52 | Burgundy and gold arcs | [Official Qatar 2022 emblem artwork](https://inside.fifa.com/en/tournaments/mens/worldcup/qatar2022/media-releases/fifa-world-cup-qatar-2022tm-official-emblem-revealed) |

Filters are generated from competitions with fixtures. The Bundesliga badge
uses the image supplied for the local preview. The layout frames the red badge
area of the original PNG. Redistribution rights for this copy are unverified.

Qatar 2022 artwork is credited to FIFA in the footer with a link to the
emblem announcement. Its use is limited to the non-commercial local
preview under [FIFA Digital Platform Terms §6.4](https://inside.fifa.com/terms-of-service).

## Scores and asset coverage

| Coverage | Count |
|---|---:|
| Exact match IDs with a verified published score | 167 / 167 |
| Distinct match dates | 136 |
| Teams | 91 |
| National teams with verified flag artwork | 32 / 32 |
| La Liga clubs with a crest | 19 / 19 |
| Ligue 1 clubs with a crest | 23 / 23 |
| Bundesliga clubs with a crest | 17 / 17 |
| Distinct named event players with a photograph | 587 / 587 |
| Players with a reuse-confirmed archive portrait | 558 |
| Additional credited profile photos for the private preview | 29 |
| Named players using a fallback | 0 / 587 |
| Key moments with a sourced player photo | 1,243 / 1,243 |
| Key moments in the captured source data | 1,243 |

Scores were checked against five [pinned StatsBomb Open Data match files](https://github.com/hudl/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/matches).
Each binding matches the source match ID, date, competition, season, both
team IDs and names, and both score fields. All five SHA-256 digests match the
values in the display manifest. Scores represent the published match score.
Shootout events appear separately, so the 2022 final shows its published
3–3 match score.

The Commons competition wordmarks and five club crests have public-domain
text-logo notices on Commons. The other club crests are identified by exact
StatsBomb team ID and name, checked against the supplied reference lists, and
stored locally as PNGs. The display manifest records the pinned source URL
and SHA-256 per new crest. The coverage audit lists each club and its source.
The crests are shown for fixture identification in the local preview.
Collection terms do not grant the clubs' underlying trademark or distribution
rights. [Football Logos Repository](https://github.com/JoseArroyave/football-logos/tree/5ab11fed47427b3003f4b276554491fe683387b1) ·
[API-Football image terms](https://www.api-football.com/terms)

| Club | Crest source |
|---|---|
| Bayern Munich | [FC Bayern München 2017 crest](https://commons.wikimedia.org/wiki/File:FC_Bayern_M%C3%BCnchen_logo_(2017).svg) |
| FSV Mainz 05 | [Official Mainz crest via Commons](https://commons.wikimedia.org/wiki/File:Logo_Mainz_05.svg) |
| Wolfsburg | [Wolfsburg crest used for the 2023/2024 fixture season](https://commons.wikimedia.org/wiki/File:Logo-VfL-Wolfsburg.svg) |
| Bochum | [VfL Bochum crest](https://commons.wikimedia.org/wiki/File:VfL_Bochum_logo.svg) |
| Olympique de Marseille | [Olympique de Marseille crest](https://commons.wikimedia.org/wiki/File:Olympique_Marseille_logo.svg) |

| Player | Photo credit and year | Source and terms |
|---|---|---|
| Lionel Andrés Messi Cuccittini | Hossein Zohrevand / Tasnim News Agency, 2022 | [Photo](https://commons.wikimedia.org/wiki/File:Lionel-Messi-Argentina-2022-FIFA-World-Cup_(cropped).jpg), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Antoine Griezmann | Anton Zaitsev / Soccer.ru, 2018 | [Photo](https://commons.wikimedia.org/wiki/File:Antoine_Griezmann_World_Cup_Trophy.jpg), [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| Kylian Mbappé Lottin | Hossein Zohrevand / Tasnim News Agency, 2022 | [Photo](https://commons.wikimedia.org/wiki/File:2022_FIFA_World_Cup_France_4%E2%80%931_Australia_-_(7)_(cropped).jpg), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

## Player archive

The archive is keyed by StatsBomb player ID and guarded by the exact source
name. The audit corroborated 587 identities against the pinned StatsBomb
lineups. Candidate images came from Wikidata image statements or free
encyclopedia lead images after identity matching. The identity crosswalk
matched the StatsBomb lineup name or nickname and country, or corroborated the
recorded team against the player's profile. The pinned secondary index was
[Reep at revision 0ec59fa](https://github.com/withqwerty/reep/tree/0ec59faa5d81615b7a8200ae6121023a3bc14ce3).
The image bytes, file page, photographer, and license are bundled locally.
Image years are retained in the archive metadata. Event cards display the
portrait and its credit without a photo year.

A reviewed team and season key can select a different photo for the same
player. The Argentina and France examples use Qatar 2022 photography.
Messi's Barcelona events use a [2018 Barcelona photo](https://commons.wikimedia.org/wiki/File:Lionel_Messi_vs_Valladolid_3.jpg),
and the 2021/22 PSG events use a [photo from October 2021](https://commons.wikimedia.org/wiki/File:Lionel_Messi_PSG_(cropped).jpg).
The Real Madrid portraits for [Sergio Ramos](https://commons.wikimedia.org/wiki/File:Sergio_Ramos_Interview_2021_(cropped).jpg)
and [Luka Modrić](https://commons.wikimedia.org/wiki/File:Luka_Modric_Interview_2021.jpg)
are dated 2021. Repeated moments with the same player and context use the
same image. The card credits include the file page and terms.

The ignored archive audit under
`.local_corpus/football-identity-review/archive-portraits/` lists all 587 IDs,
the photo coverage, and source records. The current local inventory contains
587 named players and 591 distinct decoded JPEGs including context variants.
Recovery found 554 portraits already integrated after the previously
reported 549-player checkpoint. Four further players were added during
recovery, bringing the campaign to 65 additions over the original archive.

The four recovery additions are Dimitri Liénard, Alberto Rodríguez Baró
(Tachi), Darlin Zidane Yongwa Ngameni and Alidu Seidu. Their portraits are
crops of licensed source photographs. Original Commons captions and
categories identify the players. Liénard's visible number 11 and Seidu's
visible number 2 provide additional context. Seidu's number was checked
against the [FIFA England–Ghana match report](https://www.fifatrainingcentre.com/media/native/tournaments/fifa-world-cup/2026/PMSR-M45-ENG-V-GHA.pdf).
Each crop retains the photographer, source link and CC BY-SA 4.0 or CC0
terms in the display manifest and the event detail credits.

The user subsequently authorized ordinary credited profile photos for the
private localhost preview, including photos with unconfirmed redistribution
permission. This added all 29 remaining players. Twenty-eight profile images
come from API-SPORTS and Manuel Gulde's image comes from his FotMob profile.
The crosswalk uses the pinned identity records, exact player IDs, birth dates
and established name variants. Gulde's FotMob identity was also checked
against his DFB profile and birth date.

The 29 additions are labeled Player photograph and retain their source link
and provider credit. The original photographers are uncredited. Their
redistribution rights remain unconfirmed, and their metadata explicitly
limits the approved use to the private local preview. These photos are
separate from the 558 archive images with confirmed reuse terms. The
permission record, original files, identity crosswalk and reviewed contact
sheet are under archive-portraits/ordinary-profile-review/. The current
missing-portraits.tsv has no missing IDs.

The final mapping audit checks the 167 live match IDs against the captured
catalogue, all 1,243 named events, all 587 distinct player IDs, image decoding,
exact source names, attribution, and distinct image assignments. It also
confirms that all 558 photographs present before the latest edit are
preserved. Chrome decoded all 587 base photos and seven context variants.
All 29 new profile photos passed actual event-card clicks and event detail
checks across 26 fixtures, including their source credits and image
consistency across repeated events. Desktop and mobile checks covered both
themes and all four competitions. Photo years remain absent from portrait
captions. Current receipts and screenshots are in complete-player-photo-preview/
under the local identity review directory. Earlier archive-crop checks
remain in portrait-recovery-final/.

The hero contains an explicitly labeled, generated Guardiola illustration.
The football player images use archival photography and credited profile photos.

The final coach refinement edits the existing cutout. His head is raised
slightly, with a more relaxed neck and shoulders, while retaining crossed
arms, clothing, lighting, transparency and a downward gaze. The board's
geometry, animation and interaction code were preserved. The rendered
homepage was checked at 1440px and 390px in both themes, including a complete
nine-second autoplay repeat and camera movement. Screenshots are saved in
homepage-board-proportions/ under the local identity review directory.

The current homepage matches the user's enlarged, more front-facing board
reference. The visible board is 489 canvas pixels wide, compared with 413
before this refinement. The board and coach share the same horizontal centre,
including the existing adjustment for the cutout's transparent padding. The
coach artwork, pose and vertical position are preserved.

The dressing-room background was subsequently removed at the user's request.
The current homepage uses the website's neutral light/dark surfaces behind the
same coach cutout and enlarged board. A fitted grey platform and the board share
one camera, keeping them aligned while rotating or zooming. Earlier generated
dressing-room assets and their provenance remain in the ignored local audit;
they are not required to reproduce the current homepage.

The initial view and Home reset use the same reference camera. The complete
nine-second animation repeat and changing canvas pixels passed with both
normal and reduced-motion preferences. Zoom, rotation, reset, desktop/mobile
light/dark layouts and page-wide colour harmony were checked in Chrome.
Nine local HTTP tests and eight frontend language tests passed. Current
screenshots and browser receipts are in homepage-dressing-room/.

National flags are from [flag-icons at revision ac7e0eb](https://github.com/lipis/flag-icons/tree/ac7e0eb3259eb62aa6100c435607e2fe03896a97/flags/4x3).
The complete upstream notice is below. Sources and asset keys are in the
embedded display manifest. The ignored local
`.local_corpus/football-identity-review/coverage.json` contains the full
per-match and per-identity audit.

## Verification evidence

- Prior desktop browser replay checked 163 fixtures and 1,211 event cards from
  captured catalogue responses. The live app opened the Barcelona Messi goal
  snapshot and its 3D shot view. Prior screenshots include the four competition
  scoreboards and a World Cup yellow-card detail.
- The resumption replay exercised the four remaining fixtures and 32 cards in
  a unit-level DOM harness, checking event selection and 46 exact viewer
  action bindings. It also checked all four theme mappings and all three
  portrait identity guards. This harness does not calculate browser layout.
- The running server returned a real snapshot PNG and the matching 3D shot
  record for Bochum vs Bayer Leverkusen, match 3895340 and event
  7c2798b0-6986-4566-86ce-0a351c33986c. This was an API check.
- The source check verified all 167 score bindings, 39 bundled SVG files and
  three decoded portrait JPEGs. Python regressions and frontend language tests
  passed with 71 and eight tests respectively.
- During the initial branding pass, browser access was disabled and its
  final four-fixture rendered replay was deferred. Later presentation and
  portrait checks added desktop and mobile screenshots in both themes.
  The current portrait checks and their exact scope are described above.

The current localhost preview uses the existing AI-enabled configuration.
This presentation pass was verified with the local facts mode and snapshot
viewers. The local AI choices remain available in the analysis selector.
The presentation source includes the display manifest, credited player images,
competition/team artwork and coach illustration. On 7 November 2026 the owner
authorized sharing this version with Hamzzah through the existing private
repository. That collaborator handoff does not establish public redistribution
rights for the 29 ordinary profile photos or third-party football marks. Keep
the repository private and retain the existing source credits and use-scope
metadata. Original research receipts and browser captures remain ignored.

Later refinements preserved the animation and introduced sparse X/dashed-arrow
motifs with occasional goals, limited to the top and outside margins. The
current sidebar starts with Choose a Match, search, fixture count and league
filters. Verification receipts for these final refinements remain under
match-search-first/ and top-and-side-drawings/ in the local identity audit.

## Flag-icons license

```text

The MIT License (MIT)

Copyright (c) 2013 Panayiotis Lipiridis

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies
of the Software, and to permit persons to whom the Software is furnished to do
so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Football Logos Repository notice

MIT License

Copyright (c) 2026 Jose Arroyave

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
