# Phase 0 data checks

Checked with real calls on Dec 26, 2026 (IST). Raw responses are in `data/samples/`, which is
not committed because reviews and replays contain player names and IDs.

| Source | Result | Verdict |
|---|---|---|
| Steam current players | Works for all four games, no key | **Use.** Collector built |
| Steam reviews (`GetAppReviews`) | Works for all four games, no key | **Use**, with `purchase_type=1` |
| Steam appdetails (price) | Works for all four games, no key | **Use** daily |
| Wavu Wank replays | Works; history goes back to 2024 | **Use** |
| SteamCharts | Monthly rows back to each launch month | **Use** once, for backfill |
| Official Hero Hot List | Current and previous patch, by rank and platform | **Do not automate.** NetEase's terms bar scraping |
| MarvelRivalsAPI.com | HTTP 502 on every URL tried, homepage included | **Blocked.** Retry later |
| Tekken 8 patch notes 2.05 | Page loads, dated Sep 2, 2025 | **Use** for hand labels |
| OpenDota (Dota 2) | Works, no key; match history covers patch 7.42 | **Use** as the second patch game |
| EWGF | Not tested (spot checks only) | Open |

## What changes in the build plan

1. **Reviews need `purchase_type=1` (all).** The default counts Steam purchases only, which
   returns 0 reviews for Marvel Rivals and 2 for Where Winds Meet, because they are free.
2. **The old `/appreviews/<appid>` URL is deprecated** and now redirects to the store homepage.
   Use `IUserReviewsService/GetAppReviews/v1` with an `input_json` parameter.
3. **A personal Steam key probably won't raise the review limit.** The docs give the higher limit
   to a publisher key associated with the app. Nothing tested here needed a key.
4. **Wavu Wank keeps old replays.** The game's own servers delete them at patches; Wavu Wank's
   copy does not. One window from each of six dates, Apr 2024 to Oct 2026, returned data.
5. **Replays have no battle ID.** Use `(battle_at, p1_user_id, p2_user_id)` as the key. It was
   unique in all seven windows checked.
6. **Dota 2 replaces Marvel Rivals as the second patch game** (decided Dec 26, 2026). NetEase's
   terms bar scraping the Hero Hot List, so Rivals is used for Steam data only.

## Steam reviews

| Game | All reviews | Positive | Steam purchases only |
|---|---:|---:|---:|
| Marvel Rivals | 433,029 | 323,836 | 0 |
| Where Winds Meet | 119,132 | 102,898 | 2 |
| Tekken 8 | 74,570 | 42,418 | 47,362 |
| Mortal Kombat 1 | 51,062 | 37,157 | 35,426 |

Total 677,793 reviews. At 100 a page and one request a second, the backfill is about 6,800
requests, or roughly two hours if nothing is throttled. These totals use Steam's default, which
leaves out off-topic "review bomb" periods; pass `filter_offtopic_activity=false` to include them.

## Wavu Wank replay fields

One request returns a 700-second window (5,099 to 11,381 replays in the windows checked).

- **Match:** `battle_at` (Unix time), `battle_type`, `game_version` (integer, e.g. `30306`),
  `stage_id`, `winner` (1 or 2)
- **Each player** (`p1_` and `p2_`): `chara_id`, `rank`, `power`, `rating_before`,
  `rating_change`, `rounds`, `user_id`, `polaris_id`, `name`, `area_id`, `region_id`, `lang`

In the latest window (5,333 replays), only `area_id`, `lang` and `region_id` had nulls. Characters
are numeric IDs, so `dim_character` needs an ID-to-name list.

**Volume (estimate):** the site reports 692 million games since Mar 27, 2024, about 690,000 a day.
A 14-days-before-and-after window is about 3,500 requests and 19 million replays per patch. Store
daily counts by character and rating band, or a sample, instead of every raw replay.

**Caution:** the site says ratings can't be compared between regions, so rating bands should be
set within region. Players who disconnect to avoid a loss are not recorded as losing.

## Marvel Rivals: official Hero Hot List

`marvelrivals.com/heroes_data/` embeds its numbers in a script file. The current one holds:

| Patch label | Period (UTC) | Heroes |
|---|---|---:|
| `S11-1-2026.11.13` | Nov 13 to Dec 7, 2026 | 56 |
| `S11-2-2026.12.11` | Dec 11 to Dec 25, 2026 (captured Dec 23) | 58 |

Each period has pick rate and win rate for PC and console, in Quick Play and in Competitive (all
ranks plus seven rank bands).

- **No match counts**, so confidence intervals can't be computed from this source alone.
- **One total per period**, not daily, so it supports patch-to-patch comparison only.
- **Older patches are mostly not in the archived pages.** Of six Wayback Machine copies checked,
  the five from Jan 2025 to Jul 2026 contain no numbers: those pages loaded them from a separate
  server. The Dec 8, 2026 copy has only `S11-1`, which the live page still shows. Not checked:
  whether the archive kept that server's responses (it went offline during the check).

**Terms.** NetEase's [Terms of Use](https://protocol.unisdk.easebar.com/release/latest_v530.html)
(updated Dec 15, 2024) cover its websites as well as its games. Section 4.5(a) bars using
unauthorized third-party software to "scrape information from" its services. So GameScope will not
collect this page automatically or publish data copied from it by script. The copies downloaded
for this check stay local. Ways forward:

- ask NetEase for permission;
- cite a few figures read by hand, with attribution;
- use a different game for the second patch analysis. **Chosen: Dota 2.**

MarvelRivalsAPI.com is unofficial and says the game's API was not made for third parties, so the
same clause may be a problem there too.

## Dota 2: OpenDota

**Access.** No key needed. The free tier reported 60 calls a minute and 3,000 a day. OpenDota offers
the API for building on; its FAQ's only stated condition is that service is best-effort. Credit it.

| Endpoint | Gives | Use |
|---|---|---|
| `publicMatches` | Sampled matches, 100 a page: heroes on each side, winner, time, average rank | Before and after comparisons |
| `heroStats` | Total picks and wins per hero: last 7 days by rank, plus daily totals for all ranks | Daily snapshots from now on |
| `constants/patch` | Major patch dates (7.42: Nov 18, 2026) | `patch` table |
| `constants/patchnotes` | Changes per hero, including letter patches such as 7.42a | Draft of `patch_change` |

**Checks**

- Pages came back for every date tried from Apr 12 to Dec 25, 2026. Older dates were not tried.
- Ten pages from Oct 30 to Dec 4, spanning patch 7.42, had 22 to 76 usable matches per 100 (all but
  one had 61 or more). Usable means a normal, non-turbo mode with ten known heroes, over 10 minutes.
- Over the last week, hero pick counts in 1,174 sampled matches tracked `heroStats` totals
  (correlation 0.97). Win rates only correlated at 0.23; with about 90 picks per hero that is
  mostly noise, so **win rates still need checking on a larger sample**.

**Daily snapshots.** `python collectors/dota_heroes.py` saves one file per UTC day; GitHub Actions
runs it. Two calls minutes apart showed that the seven daily numbers run oldest to newest and only
the last, the current day, still changes. Use the six finished days. Overlapping files mean up to
five missed days in a row lose no all-rank totals. The rank columns are 7-day totals, not daily, so
compare files at least seven days apart. OpenDota's rank 8 column was empty for every hero.

**Design limits**

- **7.42 has no control group.** Its notes list changes for nearly every hero, so there are no
  untouched heroes to compare against. 7.42a lists about 39 heroes, so letter patches suit the
  difference-in-differences method.
- **Letter patches have no dates in `constants/patch`.** Add those by hand.
- **Sample size (estimate).** One day's free quota gives about 210,000 usable matches, or 8,000
  picks per hero on each side of a patch. That detects win-rate changes of about 1.5 points across
  all ranks. Five days' quota brings it to about 0.7. Single rank bands need more.
- Matches carry an average rank, not each player's rating as in Tekken 8.

## Player-count collector

`python collectors/steam_players.py` writes one row per game per UTC hour to a monthly CSV.
GitHub Actions runs it and saves the files on the `data` branch.
It retries failures, is safe to rerun, and logs to `logs/steam_players.log`. First snapshot,
Dec 25, 2026, 18:46 UTC:

| Marvel Rivals | Where Winds Meet | Tekken 8 | Mortal Kombat 1 |
|---:|---:|---:|---:|
| 64,275 | 14,331 | 5,352 | 2,089 |

## Still open

- [ ] Check Dota 2 sampled win rates against `heroStats` on a larger sample
- [ ] Find release dates for the Dota 2 letter patches
