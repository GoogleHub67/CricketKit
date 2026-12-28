# Laws of Cricket Audit: Run-outs, Crossing and Dismissal Edge Cases

**Audit date:** 28 December 2026  
**Reference edition:** MCC *Laws of Cricket*, 2017 Code, 4th Edition (2026), effective publication date 1 October 2026.  
**Scope:** Run-out timing and eligibility, crossing and ends, completed runs, run-out scoring, and unusual dismissal interactions in the current Python and Scala scoring implementations.

## Executive summary

The scoring engines have useful foundations, but they are not yet fully compliant with the MCC Laws for run-out edge cases. The most consequential defect is that the domain model cannot distinguish runs completed before the wicket was broken from the run in progress at that instant. It consequently risks crediting runs that Law 18.8.2 and Law 38.5 say must not count.

This document records an audit, not a claim that every listed issue has already been fixed. Follow-up implementation work is tracked in `ROADMAP.md`.

## Reference rules

The audit uses the MCC 2026 fourth edition, not merely the older 2022 text.

- **Law 18.1:** A run is scored when batters have crossed and made good their ground from end to end.
- **Law 18.8.2:** On a run-out, runs completed before the wicket is fairly broken count. The run in progress does not.
- **Law 18.12.1.2:** For an ordinary run-out, the not-out batter returns to the wicket they left only if the batters had not crossed at the instant of dismissal. If they had crossed, the batter remains at the end reached.
- **Law 30.2:** Which batter owns a ground depends on who is in it, who remains when both are in the same ground, and, if neither is in a ground, which batter is nearer. This is more detailed than a simple striker/non-striker toggle.
- **Law 38.1:** A batter may be run out while the ball is in play, whether or not a run is being attempted, subject to the exceptions in Law 38.2.
- **Law 38.2.1.2:** A batter is not run out if the delivered ball has not made contact with a fielder before the wicket is fairly broken.
- **Law 38.2.2.2:** On a No ball, the striker is not run out when not attempting a run and the wicket-keeper alone breaks the wicket without another fielder's intervention. The runner exception is separately stated in the Law.
- **Law 38.3:** The non-striker may be run out for leaving the ground early only within the defined pre-release window. The current wording defines the endpoint as the moment the bowler's arm reaches the highest point of the normal bowling action. If the ball is not delivered, appeal/dead-ball handling and over-ball counting differ from a delivered ball.
- **Law 38.4:** In an ordinary run-out, the batter out is the batter whose ground is at the end where the wicket is fairly broken.
- **Law 38.5:** Penalty runs stand, completed runs stand, and the run in progress does not. Special runner provisions can disallow all batting-side runs and restore the surviving batter to the original end.
- **Law 38.6:** A run-out is not credited to the bowler.
- **Law 25.6.3–25.6.6:** A striker with a runner has special ground, dismissal and scoring rules.
- **Law 18.8.1 / Law 37.5:** Obstructing the field has a different completed-run rule, including a special exception where the obstruction prevents a catch.
- **Law 39:** Stumping is distinct from run-out. A striker who is out Stumped is not also recorded as Run out; a Wide can still carry its one-run penalty when the striker is Stumped.

Official references:
- MCC, *Laws of Cricket 2017 Code, 4th Edition (2026)*: https://www.lords.org/getmedia/a4ef9f77-2a25-4f5b-a286-4601f08e6334/Laws-of-Cricket-2017-Code-4th-Edition-%282026%29_5.pdf
- MCC clarification of Law 38.3 (19 January 2023): https://www.lords.org/lords/news-stories/mcc-clarifies-law-on-non-strikers-leaving-their-gr

## Findings

### 1. Completed runs versus the run in progress — critical

**Python:** `Delivery.total_runs` is summed directly by `Innings.total_runs`.  
**Scala:** `Ball.total` is summed directly by `InningsData.runs`.

Neither model stores the number of runs completed before the wicket was broken. A run-out delivery therefore cannot faithfully represent the case where one run was completed and a second was in progress when the wicket was broken. Entering both runs as delivery runs over-credits the innings.

**Required change:** represent completed running separately from the run in progress, and derive the batting-side total for a run-out from completed runs plus applicable penalty awards. Preserve the batter/extras attribution of completed runs rather than treating the whole delivery total as completed.

### 2. Crossing and end restoration — high

Python's `Delivery.batters_crossed` is a single boolean. `Innings.add_delivery` first swaps on odd `total_runs`, then swaps again when `batters_crossed` is true, then applies over-end rotation. This cannot reliably express both completed-run parity and whether the batters had crossed during the run in progress at the instant the wicket was broken. It also uses total runs, including penalty awards, as a proxy for running.

The Scala desktop workflow has no equivalent crossing-at-dismissal input. It rotates on `runs + byes + leg-byes`, then changes ends at over completion, and always places a replacement batter at striker. It does not model the ordinary run-out return-end rule.

**Required change:** represent the completed runs and crossing state at the instant of dismissal independently. Apply Law 18.12.1.2 to the surviving batter's end. Do not infer physical crossing from penalty runs.

### 3. Strike rotation and penalty runs — high

Python's rotation uses `delivery.total_runs % 2`, which includes No-ball, Wide and other penalty runs. The Scala UI has a similar calculation based on `runs + byes + leg-byes`; the data shape does not distinguish a Wide/No-ball penalty from additional running on those deliveries.

Penalty awards are not themselves completed runs between the wickets and must not be used to infer batter end changes.

**Required change:** track completed running (including running completed on Wide/No-ball deliveries) separately from penalty awards. Apply over-end rotation only after a valid over-ending delivery, and preserve the special no-ball/wide ball-count rules.

### 4. Delivered ball has not touched a fielder — high

The Python delivery model accepts a run-out dismissal without recording whether the delivered ball contacted a fielder before the wicket was broken. That makes it possible to store a dismissal that Law 38.2.1.2 says is not Run out.

**Required change:** capture the relevant fielding-contact fact in a run-out event/context, or require the scorer to confirm the umpire's adjudication and retain enough metadata to explain it. Do not silently treat every broken wicket as a valid run-out.

### 5. No-ball and wicket-keeper-only exception — high

The Python validator correctly permits Run out on a No ball in general, but it does not represent the Law 38.2.2.2 exception: striker out of ground, not attempting a run, wicket broken by the wicket-keeper alone without another fielder's intervention. The current Scala UI also allows a generic Run out selection on any No ball without this context.

**Required change:** capture whether a run was being attempted, who broke the wicket, and whether another fielder intervened. Reject or flag the exceptional not-out case. Keep the one-run No-ball penalty where the Law requires it.

### 6. Non-striker leaving the ground early — high / unsupported workflow

Neither scoring workflow models the Law 38.3 pre-delivery event. This is not an ordinary delivered-ball dismissal: the bowler's permitted window ends when the bowling arm reaches the highest point of the normal action. If the ball is not delivered, appeal and Dead ball handling apply and the event does not count as a ball in the over. If the ball is delivered and the non-striker is dismissed, that ball also does not count in the over.

**Required change:** add a distinct pre-delivery run-out event with the timing window, appeal, wicket-breaking and delivery/no-delivery facts. Do not fake this as a normal `Delivery`.

### 7. Runner-specific run-out rules — unsupported

There is no runner identity or runner ground model. The Laws provide special rules for a striker who has a runner, including the striker's ground being at the wicket-keeper's end, dismissal at that end, and disallowing all batting-side runs in specified run-out cases.

**Required change:** either implement runner-aware scoring and end ownership, or explicitly declare runner scenarios unsupported in the app and avoid claiming full Laws coverage for them.

### 8. Dismissal type validation — partial

The Python model correctly:
- prevents Timed out and Retired out from being attached to a delivery;
- prevents bowler credit for Run out;
- permits Run out and Obstructing the field on a No ball;
- permits Stumped on a Wide;
- disallows common bowler-credit dismissals on a No ball and Hit wicket on a Wide.

Remaining gaps:
- dismissal eligibility is not validated against the striker/non-striker role, so striker-only dismissal types can be attached to the non-striker;
- the app accepts a manually selected Run out or Stumped without the context needed to distinguish them under Laws 38 and 39;
- Obstructing the field requires its own run-completion/catch-prevented treatment, not the Run out scoring rule;
- the special runner provisions are absent.

### 9. Bowler credit and over counting — mostly correct foundation

Python's bowler-credit set excludes Run out and Obstructing the field. Wide and No-ball deliveries are marked invalid for the over. These are useful foundations. The pre-delivery Law 38.3 event remains absent, so the engine cannot yet represent its special no-delivery over-counting behaviour.

## Test gaps to add

The follow-up implementation should include focused tests for:

1. Run-out with zero completed runs and one run in progress.
2. Run-out after one completed run, with the next run in progress and batters already crossed.
3. Run-out after an even number of completed runs, with batters not yet crossed in the next run.
4. Run-out after an even number of completed runs, with batters crossed in the next run.
5. Penalty-only No-ball/Wide runs not changing ends by themselves.
6. Completed running on a No ball/Wide changing ends independently of the penalty.
7. Run-out on No ball retaining the No-ball penalty but excluding the run in progress.
8. No-ball, striker not attempting a run, wicket-keeper alone: not Run out.
9. Run-out where the delivered ball had not contacted a fielder: not out.
10. Non-striker run-out before release, including the release-window boundary and no-delivery over count.
11. Ordinary run-out where the surviving batter returns to the wicket left versus remains at the reached end.
12. Runner-specific run-out scoring and end restoration, if runner support is implemented.
13. Obstructing the field with completed runs and the catch-prevented exception.
14. Striker-only dismissal types rejected when the dismissed player is the non-striker.
15. Stumped on Wide retains the Wide penalty; Stumped on No ball is rejected.

## Overall status

**Audit result: gaps found; full Laws compliance not yet achieved.**

The most urgent work is a richer run-out event model shared by Python and Scala. A single `batters_crossed` boolean and a generic wicket selector are not sufficient to implement Laws 18, 25, 30, 38 and 39 accurately. Until the follow-up items are implemented and tested, CricketKit should describe its scorer as supporting common run-out entry, not complete Laws-compliant run-out adjudication.


## Implemented scope decision

CricketKit now explicitly supports the no-runner workflow only. Both desktop scorers and the Python/Scala scoring models do not expose a runner identity or runner ground mapping. As a result, Law 25.6 runner-specific dismissal and scoring cases, including the special Law 38.5 run-disallowance and return-to-original-end provisions, are unsupported. Do not describe the current scorers as fully compliant for matches in which a batter has a runner.
