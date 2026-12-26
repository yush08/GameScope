# Did Tekken 8 patch 3.02.01 change who wins?

**No clear effect.** The patch (Aug 19, 2026) targeted five characters. In the two weeks after it,
none of their win rates moved more than those of characters it left alone. The data rules out
changes larger than about 1.5 percentage points for all five.

![Change in win rate for each character with 95% intervals](tekken_3.02.01.png)

| Character | Official change | Win rate before | After | Effect, points (95% interval) | Pick rate |
|---|---|---:|---:|---:|---:|
| Bryan | Nerf | 49.3% | 49.4% | -0.1 (-1.1 to +0.8) | -8% |
| Kazuya | Nerf | 48.0% | 48.4% | +0.2 (-0.8 to +1.1) | +1% |
| Nina | Nerf | 50.1% | 50.8% | +0.5 (-0.4 to +1.4) | +4% |
| Lili | Unclear direction | 50.6% | 50.6% | -0.2 (-1.1 to +0.7) | +13% |
| Leroy | Unclear direction | 50.6% | 50.8% | 0.0 (-0.9 to +0.9) | -5% |

"Effect" is the change after subtracting the average change of the 36 untouched characters. "Pick
rate" is the relative change in how often the character was chosen.

**Pick rates:** Lili's 13% rise is the only one that stands out: untouched characters' pick rates
typically moved by about 5.5%. With five characters checked, one such result is a hint, not proof, and
the patch also brought new costumes and a new character. Bryan's 8% fall is within the usual range.

## How it was measured

- **Data:** 3.07 million ranked matches by about 277,000 players from
  [Wavu Wank](https://wank.wavu.wiki): one 700-second window in every six, spread evenly over 14
  days either side of the patch.
- **Skill:** win rates are compared within five skill bands, set separately for each region, with
  the mix of bands held fixed. A character can't look stronger because better players picked it up.
- **Comparison:** the untouched characters show what happened to everyone, such as the cut in
  maximum health from 200 to 190. Mirror matches are left out.
- **Uncertainty:** intervals count players rather than matches, and allow for how much untouched
  characters move anyway.
- **Fake-date check:** the same method, applied to a made-up patch a week earlier, flagged 2 of 36
  untouched characters. About 2 are expected by chance.

## Limits

- **Bob arrived with the patch** and took about 9% of picks. His matches are left out, but some
  players switched to him.
- **"Untouched" characters still got bug fixes,** which may have moved some of them slightly.
- **Small effects can't be seen.** A shift under about 1 point would not stand out here.
- **One patch, and a small one.** This says nothing about larger balance updates.
- **Disconnects are not recorded as losses** in the source.
- The buff and nerf labels were made by hand from the
  [official notes](https://www.bandainamcoent.com/news/tekken-8-patch-notes-v3-02-01). See
  [patch_change.csv](../dbt/seeds/patch_change.csv).
