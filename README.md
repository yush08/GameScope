# GameScope

**Do balance patches in live games actually work?** GameScope collects match, player and review data
for five games, and measures whether the characters a patch targeted really got stronger or weaker.

**[See the live site](https://yush08.github.io/GameScope/)** · [Read the report](docs/tekken_ranking.md)

![Average intended effect of eight Tekken 8 patches with 95% intervals](docs/tekken_ranking.png)

## What I found

From a sample of 24 million ranked Tekken 8 matches:

- **Four of eight patches moved win rates the way they were meant to, but only one did so with strong
  evidence.** Patch 1.04 moved its 14 targeted characters 0.73 points in the intended direction
  (95% interval 0.59 to 0.87).
- **Bigger patches did not have bigger effects.** Patch 3.01.01 nerfed 28 characters, and none of them
  moved clearly.
- **Some apparent wins were already under way.** Patch 2.00.02 came before the largest fall in the
  study, 4.6 points for Jack-8, but his lead was shrinking before the patch arrived.
- **Fixing balance and pleasing players were different things.** None of those four patches moved
  Steam reviews more than usual, while both season launches were followed by sharp falls: positive
  reviews went from 52% to 13% after 2.00, and from 66% to 22% after 3.00.
- **No Dota 2 patch clearly changed its reviews.** Of 20 patches, only 7.42 was followed by an unusual
  rise, and that came with the Steam Awards: the same jump happened a year earlier with no patch nearby.

The [full report](docs/tekken_ranking.md) covers every patch, how far to trust each result, and what
this method can't show.

And from 801,000 matches of Dota 2, by the same test:

- **Patch 7.41f worked, through its nerfs.** The 21 nerfed heroes fell 1.03 points on average, while the
  8 buffed ones did not move. Over all 29 the effect is 0.74 points (95% interval 0.52 to 0.96), with
  fair evidence. The [Dota 2 report](docs/dota_7.41f.md) has the details.

## How it works

```mermaid
flowchart LR
    steam[Steam<br/>players, reviews, prices] --> raw
    wavu[Wavu Wank<br/>Tekken 8 matches] --> raw
    dota[OpenDota<br/>Dota 2 matches] --> raw
    subgraph pg [PostgreSQL]
        raw[raw<br/>as collected] -->|dbt| staging[staging<br/>cleaned] -->|dbt| marts[marts<br/>results]
    end
    marts --> report[Report and charts]
    marts --> site[Website and dashboard]
    marts --> ai[AI analyst<br/>read-only]
```

- **Collection:** GitHub Actions saves player counts, prices and Dota 2 hero totals to the
  [`data` branch](../../tree/data). The large downloads can be stopped and resumed without losing or
  repeating rows.
- **Modelling:** dbt builds and tests every table, from raw rows to patch verdicts.
- **Checks:** every push runs the unit tests, then builds the whole pipeline on an empty database.

**Built with** Python, SQL, PostgreSQL, dbt, GitHub Actions, Streamlit, JavaScript and the Claude API.

## How the effect is measured

Win rates drift even when nothing is patched, so comparing before with after isn't enough.

1. **Compare with untouched characters.** Each targeted character's change is measured against the
   characters the patch left alone, over the same two weeks before and after, within the same region
   and skill band (difference-in-differences).
2. **Repeat it on a fake patch date.** The same test runs on a made-up date a week before each patch,
   where the effect should be about zero. No patch "worked" there, but seven of the eight leaned slightly that way, so I rate small
   effects as weak evidence.
3. **Set the rule first.** What counts as "worked" was fixed after the first patch (3.02.01) and before the
   other seven were analysed.

**Reviews are judged differently.** They come in waves, and a textbook margin of error raised a false
alarm on about one in five dates with no patch. So a change counts as unusual only if it is larger than
95% of the changes on dates with no patch nearby. It shows what players said, not what caused it.
Copied text is left out: about one in ten Dota 2 reviews used words posted 50 or more times that day,
mostly "The Best Game", and nearly all of them were positive.

## What's in the project

| Part | Status |
|---|---|
| Tekken 8 patch ranking | Done: eight patches, 24 million matches compared |
| Dota 2 patch 7.41f | Done: 801,000 matches compared. See the [report](docs/dota_7.41f.md) |
| Steam pipeline | Done: 1.2 million reviews of five games, with player counts and prices still collecting |
| Reviews around patches | Done: share of positive Steam reviews before and after 20 Tekken 8 and 20 Dota 2 patches |
| Website and dashboard | Done: every character's change and daily win rate, patch by patch |
| AI analyst | Built: turns a question into one checked, read-only query. Its answers have not been scored yet |
| Player-count forecast | Planned, once there are enough weeks of history |

![Weekly share of positive Steam reviews since launch, and recent hourly players, for four games](docs/daily_overview.png)

## Try it

The dashboard needs no database or keys, only Python 3.12:

```
git clone https://github.com/yush08/GameScope.git
cd GameScope
pip install -r dashboard/requirements.txt
python -m streamlit run dashboard/app.py
```

To run the full pipeline, the website or the AI analyst, see [docs/setup.md](docs/setup.md).

**Where to look first:** [the patch-effect SQL](dbt/macros/patch_impact.sql),
[the resumable match loader](loaders/tekken_replays.py),
[the AI analyst's query guard](analyst/guard.py) and [what each source provides](data_checks.md).

## Credits

Tekken 8 matches come from [Wavu Wank](https://wank.wavu.wiki), Dota 2 data from
[OpenDota](https://www.opendota.com), and player counts, reviews and prices from Steam. Reviewers'
Steam IDs are not stored.

Not affiliated with or endorsed by Valve, NetEase, Bandai Namco or Warner Bros. Games.
