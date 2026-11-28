# NFL Franchise Market Index

**What if NFL teams traded like stocks?** This project ranks all 32 NFL franchises as if they were market assets. It weighs each team's long-term "fundamentals" (all-time win percentage) against its recent "momentum" (recent win rate and point differential). Each team then gets a market signal: Blue Chip, Buy, Hold, Sell or Speculative.

**[▶ Live dashboard](https://nfl--market-index.streamlit.app/)** · Python · pandas · Streamlit · Altair · pytest

![Dashboard screenshot](images/dashboard.png)

---

## Why I built it

Most team rankings look only at last season or only at history. Investors deal with the same tension: a blue-chip company can be in a slump, and a small-cap can be on a run. I wanted one score that captures both, plus a signal that flags the gap between them.

## What the index shows (2021–2025 momentum window)

| | Teams |
|---|---|
| **Blue Chip** (strong legacy and strong recent form) | Kansas City Chiefs, San Francisco 49ers |
| **Buy** (recent form well above history) | Buffalo Bills, Philadelphia Eagles, Detroit Lions, Cincinnati Bengals, Tampa Bay Buccaneers |
| **Biggest "Sell"** | Chicago Bears: a top-five all-time franchise with one of the league's weakest recent stretches |

Across all 32 teams, the index gives 2 Blue Chip, 5 Buy, 8 Hold, 12 Sell and 5 Speculative ratings. The **Detroit Lions** are the clearest example of why the momentum signal matters. Their all-time score is in the bottom third of the league (31/100), but their recent score is 63/100, which earns a **Buy**.

## How it works

```
 EXTRACT                        TRANSFORM                           LOAD / VISUALIZE
 ───────                        ─────────                           ────────────────
 Wikipedia all-time NFL     →   Clean scraped table, map team   →   Streamlit dashboard
 win-loss table (scraped)       names to abbreviations              - ranked index table
                                Game rows → team-game rows          - top/bottom 10 chart
 nflverse game data         →   Normalize relocated franchises      - legacy vs momentum
 (7,276 games, 1999–2025)       Recent win % & point diff/game        scatter
                                Scores, signals, classifications    - team detail view
            │                                   │
            └────────── cached to /cache ───────┘
```

1. **Extract** (`data.py`). Scrapes the all-time franchise win-loss table from Wikipedia with `requests` and `pandas.read_html`, and pulls game-level history from nflverse. Both are cached locally, and a sidebar toggle refreshes them.
2. **Transform** (`market.py`). Each game becomes two team-game rows, one from each team's side. Relocated-franchise codes (`OAK`, `SD`, `STL`, `LA`) are mapped to current teams. Then a pandas `groupby` aggregates recent wins, losses, ties and point differential.
3. **Score.** Every metric is min-max scaled to 0–100.
   ```
   recent score = 65% recent win % + 35% point differential per game
   market score = 60% all-time score + 40% recent score
   momentum     = recent score − all-time score
   ```
   The dashboard slider sets the momentum window anywhere from 3 to 10 seasons.
4. **Signal.** Rule-based functions classify each team:

   | Signal | Rule of thumb |
   |---|---|
   | **Blue Chip** | All-time and recent scores both ≥ 75 |
   | **Buy** | Momentum ≥ +15 and recent score ≥ 55 |
   | **Sell** | Momentum ≤ −20 with a recent score under 60, or momentum ≤ −35 |
   | **Speculative** | Weak history and weak recent form |
   | **Hold** | Everything else |

   For fun, each team also gets a Star Wars-themed classification: Jedi Dynasty, Fallen Order, Rebel Rising, Outer Rim Rebuild, Mandalorian Wild Card, or Republic Middle Class.

## Run it locally

```bash
git clone https://github.com/williampiecyk/nfl-franchise-market-index.git
cd nfl-franchise-market-index
pip install -r requirements.txt
python -m streamlit run finalproject/app.py
```

Cached data ships with the repo, so the app runs immediately. To pull fresh data, check **"Refresh source data"** in the sidebar.

## Tests

```bash
pytest
```

The 6 unit tests cover:
- the market-signal rules
- the Star Wars classification rules
- the game-row to team-game-row conversion
- relocated-franchise normalization
- an end-to-end check that the index contains all 32 teams

## Project structure

```
finalproject/
  data.py      # extract: scraping + nflverse download, with caching
  market.py    # transform: reshaping, aggregation, scoring, signals
  app.py       # Streamlit dashboard
tests/
  test_package.py
cache/         # cached source data
images/        # README screenshot
```

## What I'd add next

- Backtest the signals: do "Buy" teams actually improve the following season?
- Add strength of schedule to the recent score
- Let users adjust the 60/40 weighting in the dashboard

---

*Originally built as the final project for IST 356 (Programming Techniques for Data Analytics) at Syracuse University's iSchool, Spring 2026.*
