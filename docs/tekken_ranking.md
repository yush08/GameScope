# Which Tekken 8 balance patches worked?

**Four of eight did, and only one convincingly.** Patch 1.04 (May 2024) moved its buffed characters
up and its nerfed ones down, and the evidence is strong. Patches 1.09.01, 2.00.02 and 2.03.01 also
pass the test, with weaker evidence. The other four made no clear difference to who wins. None
backfired.

![Average intended effect of eight patches with 95% intervals](tekken_ranking.png)

| Rank | Patch | Released (UTC) | Buffs / nerfs | Effect, points (95% interval) | Moved as intended | Fake date | Result |
|---:|---|---|---:|---:|---:|---:|---|
| 1 | 1.09.01 | Oct 29, 2024 | 0 / 3 | +0.80 (+0.27 to +1.33) | 3 of 3 | +0.33 | Worked, fair evidence |
| 2 | **1.04** | May 8, 2024 | 8 / 6 | +0.73 (+0.59 to +0.87) | 12 of 14 | +0.14 | **Worked, strong evidence** |
| 3 | 2.00.02 | Apr 17, 2025 | 0 / 24 | +0.57 (+0.27 to +0.88) | 18 of 24 | +0.21 | Worked, weak evidence |
| 4 | 2.03.01 | Jul 7, 2025 | 1 / 10 | +0.37 (+0.07 to +0.67) | 9 of 11 | +0.25 | Worked, weak evidence |
| 5 | 3.01.01 | May 27, 2026 | 0 / 28 | +0.17 (-0.28 to +0.61) | 18 of 28 | +0.11 | No clear effect |
| 6 | 2.02 | Jun 3, 2025 | 5 / 24 | +0.03 (-0.26 to +0.31) | 14 of 29 | -0.05 | No clear effect |
| 7 | 1.08.01 | Sep 30, 2024 | 9 / 2 | +0.01 (-0.34 to +0.37) | 6 of 11 | +0.16 | No clear effect |
| 8 | 3.02.01 | Aug 19, 2026 | 0 / 3 | -0.18 (-0.73 to +0.37) | 1 of 3 | +0.07 | No clear effect |

"Effect" is how far the targeted characters moved in the intended direction, on average, in
percentage points of win rate and relative to the characters the patch left alone. "Fake date" is the
same test at a made-up patch a week earlier, where the answer should be about zero.

## What stands out

- **1.04 changed the most characters clearly.** Eight of its 14 moved further than chance allows, all
  in the intended direction. Leroy and Zafina rose 1.7 points and were picked 71% and 61% more
  often. Dragunov fell 1.6 and Azucena 1.4.
- **1.09.01 was small.** Dragunov fell 1.2 points and Heihachi 1.0; Alisa's change was not clear.
  Heihachi was a month old and already falling by a similar amount before the patch, so only
  Dragunov's fall looks like the patch's doing.
- **2.00.02's biggest falls had already begun.** Jack-8 fell 4.6 points, the largest move in the study,
  but his lead over untouched characters was already shrinking: 6.5 points two weeks before the
  patch, 3.9 the week before, then 0.3 the week after. The patch probably sped up his fall. Anna fell
  2.1 points, but no faster than she was already falling. Most of the other 22 did not move clearly.
- **More changes did not mean more effect.** 3.01.01 nerfed 28 characters and none moved clearly.
- **1.08.01's buffs did not show.** Of nine buffed characters, only Devil Jin clearly rose.

Patch 1.11 is not ranked: it changed only Clive, with moves both strengthened and weakened. His win
rate fell 2.7 points (2.0 to 3.4) and his pick rate 41%.

## How much to trust each result

At the fake dates no patch gets a "worked" result, which is what should happen, and 3 of 197 untouched
character results were flagged, fewer than the 10 expected by chance. But seven of the eight fake
effects lean slightly positive. Targeted characters were often already drifting the intended way
before their patch, so small effects may be partly drift.

- **1.04, strong:** its effect is five times its fake-date value, with a narrow interval.
- **1.09.01, fair:** more than twice its fake-date value, but only three characters.
- **2.00.02, weak:** it came 16 days after the 2.00 season launch, while results were still settling:
  5 of its 24 targets, including Jack-8 and Anna, were already moving at the fake date. Maximum health and matchmaking changed too.
- **2.03.01, weak:** its fake-date value is two thirds of its effect, so drift could explain most of it.
- **2.02, hard to judge:** only seven characters were left alone to compare with.

The "worked" rule was fixed after 3.02.01 was analysed and before the other seven were. These
strength ratings were added afterwards.

## How it was measured

- **Data:** 24 million sampled ranked matches from [Wavu Wank](https://wank.wavu.wiki), one 700-second
  window in every six, from 14 days before each patch to 14 days after. The matches around 1.11
  add another 3 million. Mirror matches, draws and matches with newly arrived characters are not counted.
- **Rule:** a patch *worked* if its buffed characters rose and its nerfed ones fell, on average, with
  the whole 95% interval above zero. It *backfired* if the whole interval is below zero. Characters
  with mixed changes are left out.
- **Comparison:** each change is measured against untouched characters in the same weeks, within five
  skill bands per region. Mirror matches and newly arrived characters are left out.
- **Labels:** made by hand from the official notes, by counting moves strengthened and weakened, not how
  much each matters. See [patch_change.csv](../dbt/seeds/patch_change.csv).

The [3.02.01 write-up](tekken_3.02.01.md) explains the method in more detail. Every character's
result is charted for [1.04](tekken_1.04.png), [1.08.01](tekken_1.08.01.png),
[1.09.01](tekken_1.09.01.png), [1.11](tekken_1.11.png), [2.00.02](tekken_2.00.02.png),
[2.02](tekken_2.02.png), [2.03.01](tekken_2.03.01.png), [3.01.01](tekken_3.01.01.png) and
[3.02.01](tekken_3.02.01.png).

## Limits

- **"Worked" means win rates moved the intended way.** A patch can also aim to make a character less
  frustrating to face, which this can't see.
- **Effects are relative.** When nerfed characters win less, the others win more, which makes the gap look
  somewhat larger.
- **Matchmaking hides some change.** Players whose results drop meet easier opponents, which pulls win
  rates back towards 50%.
- **Only the first two weeks are covered.** Slower effects are missed.
- **Some patches could not be ranked.** 1.05, 2.00, 2.01, 3.00 and 3.00.02 changed nearly everyone,
  leaving too few characters to compare with, and 1.11 has no clear direction. The two big season
  launches are among them.
