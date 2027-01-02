# CricketKit Hub

A separate Flutter application for CricketKit's companion experience. It is isolated from the existing Python/Scala desktop scoring application.

## Main destinations

1. **LATEST HIGHLIGHTS** — CricketData country list, follow/unfollow controls, current-match score/status feed, match detail pages and ESPNcricinfo editorial headlines.
2. **SCORING TOOLS** — native mobile scoring entry plus links to the existing desktop scorer releases.
3. **CRICKET ARCADE** — a two-over timing-based batting challenge.
4. **LOCAL MATCH** — an offline match against the computer with configurable team names, 2/5/10-over formats, batting choices, a chase simulation and ball-by-ball commentary.\n5. **CRICKET TOOLKIT** — offline run-rate and chase calculators, partnership-rate calculator, cricket rules quiz, field-placement scenarios and a locally saved followed-team shortlist.
6. **CRICKET CENTRE** — searchable match, series and player catalogues; detailed match information and scorecards; series fixtures and a clearly labelled derived results table; saved matches, followed players and recently viewed matches.

## Requirements

- Flutter stable SDK (Dart 3.3+)
- A CricketData API key for live match/country data: https://cricketdata.org/

The API key is entered in Settings and stored using platform secure storage (Apple Keychain or Android encrypted storage). It is not committed to this repository.

## Run locally

    cd hub
    flutter pub get
    flutter run

## Test and analyze

    flutter analyze
    flutter test

## Build

    flutter build windows
    flutter build linux
    flutter build macos
    flutter build apk
    flutter build ipa

Windows/Linux/macOS builds require the relevant Flutter desktop toolchains. Android requires Android SDK tooling. iOS app compilation can be checked on macOS with --no-codesign. A distributable IPA requires Xcode signing certificates, a provisioning profile and an Apple developer team.

## Data providers and refresh behaviour

- **Match data:** CricketData's documented `countriesList` and `currentMatches` endpoints. The first page is loaded initially, with offset-based Load more pagination. Team aliases normalize common abbreviations and nicknames before followed-country filtering.
- **Editorial news:** ESPNcricinfo's cricket RSS feed at https://www.espncricinfo.com/rss/content/story/feeds/0.xml. The Hub displays publisher headlines and feed summaries and opens the original article on ESPNcricinfo. It does not scrape or reproduce full articles.
- **Caching:** match/country responses are cached locally and reused for up to 10 minutes before automatic refresh; editorial headlines are cached for 15 minutes. Pull-to-refresh forces a refresh. Cached content remains visible if a refresh fails.

## Mobile scorer scope

The initial mobile scorer supports editable team names, batting-side selection, runs, wides, no-balls, byes, leg-byes, wickets, a delivery list and undo/reset. It is a local-only scorer foundation. Full player lineups, advanced dismissal adjudication, innings transitions, match persistence and synchronization with the Python scoring service remain future work.

## Offline local match

The Local Match mode runs entirely on-device and does not call CricketData. Configure two team names and a 2, 5 or 10-over match, play the first innings using defensive, balanced or attacking batting choices, then simulate the computer's chase. It includes a live score, target, innings summary and ball-by-ball commentary. Outcomes are arcade-style and are not intended as a full Laws adjudication engine.

## Current scope

This is an early functional foundation, not a finished app-store release. Preferences and mobile scoring sessions are local to the device; cloud sync, user accounts and push notifications remain future work.

## Continuous integration

The `Build CricketKit Hub` GitHub Actions workflow runs automatically when changes are pushed to `hub/**` or the workflow file on the `feature/cricketkit-hub` branch. It analyzes and tests the Flutter project, then builds the supported Windows, Linux, macOS and Android targets. The workflow can also be started manually from a branch where GitHub exposes the workflow dispatch control.
\n\n## Cricket Toolkit\n\nThe Cricket Toolkit works offline. Its run-rate calculator interprets overs in cricket notation (for example, 15.2 means 15 overs and 2 legal balls), and its chase calculator uses legal balls remaining. It also includes a partnership-rate calculator, a short rules quiz, field-placement scenarios and a followed-team list stored on the device. These are utility and learning tools, not official match records or DLS calculations.\n

## Cricket Centre and analytics

Cricket Centre is labelled version 05. It normalizes nested player and match API records, keeps basic list data visible when extended details are unavailable, and provides player bio fields where supplied. The match archive uses CricketData's paginated all-matches catalogue, year filters and a local cache. Provider coverage is not a complete record of every match ever played.

Country preferences are searchable, multi-select, include the requested cricket nations and territories, and can be selected or cleared in bulk. Regional and domestic competitions have a separate tab with region filters and saved competition favourites. Competition suggestions use the user's followed countries. Men, Women and Under-age categories are available in Cricket Centre filters. Appearance settings offer System, Light and Dark modes, persisted locally.


The Cricket Centre uses CricketData's documented `matches`, `match_info`, `match_scorecard`, `series`, `series_info`, `players` and `players_info` endpoints. Match and player watchlists plus recent match IDs are stored locally. Series results are summarized from completed provider match statuses and are explicitly not represented as official points tables. Provider availability and plan permissions may limit particular scorecard/player details.

The Match Analytics worksheet accepts manually entered delivery data and draws a wagon wheel, runs-per-over (Manhattan) chart and fall-of-wickets timeline. It is an independent analysis worksheet and does not modify a mobile scorer session. Push notifications, account sync and background live alerts are not included; those require a backend and platform notification/consent setup.


## Personalisation and usability

- The Cricket Toolkit includes a bundled JSON bank of 40 original cricket knowledge questions. Questions and answer choices are shuffled; questions are not repeated until the bank is exhausted. The quiz works offline and does not scrape HTML or depend on a third-party quiz service.
- Calculator inputs accept numeric characters only (overs also allow the decimal separator). The chase calculator separates target, current score and legal balls remaining; its example baseline is 181 to win, 120 scored and 30 balls left (12.20 runs per over).
- Cricket Centre player search starts automatically while typing, with a short debounce; pressing Enter is not required.
- Match and player detail text is selectable and copyable. Empty provider responses now explain whether details were unavailable instead of rendering a blank page.
- Recently opened matches retain their names and team details locally, rather than displaying only opaque match IDs.
- Users can save a Men/Women/All preference, favourite countries and favourite players. Preferences, watchlists and recent history are stored on-device with SharedPreferences; no account or cloud sync is implied.
- The UI uses a restrained system sans-serif font and selectable text for practical reading and copying.
