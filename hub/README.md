# CricketKit Hub

A separate Flutter application for CricketKit's companion experience. It is isolated from the existing Python/Scala scoring application.

## Main destinations

1. **LATEST HIGHLIGHTS** — CricketData country list, follow/unfollow controls, and current-match score/status feed. Editorial cricket news is a separate integration because CricketData's documented API focuses on cricket data, not article publishing.
2. **SCORING TOOLS** — links to the existing desktop scorer releases. A mobile-native scoring workflow is planned separately.
3. **CRICKET GAMES** — a playable two-over batting arcade with timing-based shot selection.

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

## API behaviour

The first integration uses the documented countriesList and currentMatches endpoints from https://cricketdata.org/how-to-use-cricket-data-api.aspx. Match updates are user-refreshed in this first version; no aggressive polling is used. Country matching is best-effort against team names returned by the API.

CricketData documents a default page size of 25 rows and includes usage information in the response. The app currently requests the first page only. It does not scrape sites or claim to provide editorial articles.

## Current scope

This is an early functional foundation, not a finished app-store release. Preferences are local to the device; cloud sync, user accounts, push notifications, richer match detail, mobile scoring, and a dedicated editorial-news provider remain future work.
