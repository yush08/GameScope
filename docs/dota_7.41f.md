# Did Dota 2 patch 7.41f work?

**Yes: its nerfs did, but its buffs did not show.** Patch 7.41f (September 15, 2026) moved the 29 heroes
it buffed or nerfed 0.74 points of win rate in the intended direction, on average (95% interval 0.52 to
0.96). The 21 nerfed heroes fell 1.03 points on average. The 8 buffed heroes did not move (-0.02).

![Change in win rate of the 35 heroes changed by 7.41f](dota_7.41f.png)

| | Effect, points (95% interval) | Moved as intended |
|---|---:|---:|
| Patch 7.41f | **+0.74** (+0.52 to +0.96) | 23 of 29 |
| Same test at a fake date a week earlier | +0.28 (-0.02 to +0.57) | 17 of 29 |

"Effect" is measured against the 92 heroes the patch left alone.

## What stands out

- **Shadow Fiend and Lina were hit hardest.** Shadow Fiend fell 6.2 points, from 48.2% to 42.3% of
  matches won, and was picked 36% less often. Lina fell 2.8. Both had been among the most picked heroes.
- **Seven nerfed heroes clearly fell, and none clearly rose:** Shadow Fiend, Lina, Clockwerk, Spectre,
  Lifestealer, Slardar and Bounty Hunter. The last two only just count.
- **The result does not rest on Shadow Fiend alone.** Without him the average is still about 0.55 points.
- **No buffed hero clearly rose.** Chen even fell 3.3 points, but he is rarely picked, so that could be
  chance. Most of the buffs were a single change.
- **Two heroes with mixed changes fell sharply.** Treant Protector lost 4.8 points and Underlord 2.9.
  They are left out of the average, because their changes had no single direction.

## How much to trust it

**Fair evidence.** The test at a fake date finds no clear effect, which is what should happen, and only
1 of 92 untouched heroes was flagged there, fewer than the 5 expected by chance. But the fake effect
leans the intended way by 0.28 points, over a third of the real one, so part of the effect may be drift.

The rule for "worked" was fixed on the Tekken 8 patches, before any Dota 2 result was seen. I looked at
the numbers twice while matches were still arriving; the verdict was "worked" each time.

## How it was measured

- **Data:** 1.2 million sampled public matches from [OpenDota](https://www.opendota.com), from 14 days
  before the patch to 14 days after. The 801,000 All Pick matches with a known skill level are compared.
  Turbo and other modes are left out.
- **Method:** the same as for [Tekken 8](tekken_ranking.md), within skill bands set by medal.
- **Labels:** made from the official patch notes by counting changes made stronger and weaker, not how
  much each matters. See [patch_change.csv](../dbt/seeds/patch_change.csv).

## Limits

- **It is one patch.** It was chosen because it changed only 35 heroes and had no other patch within two
  weeks. It says little about Dota 2 patches in general.
- **Small effects on one hero are hard to see.** A typical hero's change is good to about 1.2 points.
- **Only the first two weeks are covered,** and players may need longer to learn a buffed hero.
- **Effects are relative.** When nerfed heroes win less, the others win more, which makes the gap look
  somewhat larger.
