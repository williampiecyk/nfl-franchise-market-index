from pathlib import Path
from io import StringIO

import pandas as pd
import requests


ALL_TIME_RECORDS_URL = (
    "https://en.wikipedia.org/wiki/List_of_all-time_NFL_win%E2%80%93loss_records"
)
NFLVERSE_GAMES_URL = (
    "https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv"
)

CACHE_DIR = Path("cache")
ALL_TIME_CACHE = CACHE_DIR / "all_time_records.csv"
GAMES_CACHE = CACHE_DIR / "nflverse_games.csv"


TEAM_NAME_TO_ABBR = {
    "Arizona Cardinals": "ARI",
    "Atlanta Falcons": "ATL",
    "Baltimore Ravens": "BAL",
    "Buffalo Bills": "BUF",
    "Carolina Panthers": "CAR",
    "Chicago Bears": "CHI",
    "Cincinnati Bengals": "CIN",
    "Cleveland Browns": "CLE",
    "Dallas Cowboys": "DAL",
    "Denver Broncos": "DEN",
    "Detroit Lions": "DET",
    "Green Bay Packers": "GB",
    "Houston Texans": "HOU",
    "Indianapolis Colts": "IND",
    "Jacksonville Jaguars": "JAX",
    "Kansas City Chiefs": "KC",
    "Las Vegas Raiders": "LV",
    "Los Angeles Chargers": "LAC",
    "Los Angeles Rams": "LAR",
    "Miami Dolphins": "MIA",
    "Minnesota Vikings": "MIN",
    "New England Patriots": "NE",
    "New Orleans Saints": "NO",
    "New York Giants": "NYG",
    "New York Jets": "NYJ",
    "Philadelphia Eagles": "PHI",
    "Pittsburgh Steelers": "PIT",
    "San Francisco 49ers": "SF",
    "Seattle Seahawks": "SEA",
    "Tampa Bay Buccaneers": "TB",
    "Tennessee Titans": "TEN",
    "Washington Commanders": "WAS",
}


def _clean_column_name(column: object) -> str:
    """Convert a scraped table column name into a predictable snake-case name."""
    return (
        str(column)
        .strip()
        .lower()
        .replace("%", "pct")
        .replace(".", "")
        .replace("–", "_")
        .replace("-", "_")
        .replace(" ", "_")
    )


def _to_number(series: pd.Series) -> pd.Series:
    """Convert scraped numeric strings into pandas numeric values."""
    return pd.to_numeric(
        series.astype(str).str.replace(r"[^0-9.\-]", "", regex=True),
        errors="coerce",
    )


def load_all_time_records(
    url: str = ALL_TIME_RECORDS_URL,
    cache_file: Path = ALL_TIME_CACHE,
    refresh: bool = False,
) -> pd.DataFrame:
    """Load all-time NFL franchise records from a scraped table.

    The first run reads the Wikipedia table with ``pandas.read_html`` and caches
    the cleaned table. Later runs use the cache unless ``refresh`` is true.
    """
    if cache_file.exists() and not refresh:
        return pd.read_csv(cache_file)

    response = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0 IST356 final project data scraper"},
        timeout=30,
    )
    response.raise_for_status()
    tables = pd.read_html(StringIO(response.text))
    records = max(tables, key=len).copy()
    records.columns = [_clean_column_name(column) for column in records.columns]

    team_column = next(
        column for column in records.columns if "team" in column or "franchise" in column
    )
    wins_column = next(column for column in records.columns if column in {"won", "wins", "win"})
    losses_column = next(
        column for column in records.columns if column in {"lost", "losses", "loss"}
    )
    pct_column = next(column for column in records.columns if "pct" in column)

    clean = pd.DataFrame(
        {
            "team": records[team_column].astype(str).str.replace(r"\[[^\]]+\]", "", regex=True).str.strip(),
            "all_time_wins": _to_number(records[wins_column]),
            "all_time_losses": _to_number(records[losses_column]),
            "all_time_win_pct": _to_number(records[pct_column]),
        }
    )
    clean = clean[clean["team"].isin(TEAM_NAME_TO_ABBR)].copy()
    clean["team_abbr"] = clean["team"].map(TEAM_NAME_TO_ABBR)
    clean["all_time_games"] = clean["all_time_wins"] + clean["all_time_losses"]

    cache_file.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(cache_file, index=False)
    return clean


def load_nflverse_games(
    url: str = NFLVERSE_GAMES_URL,
    cache_file: Path = GAMES_CACHE,
    refresh: bool = False,
) -> pd.DataFrame:
    """Load historical nflverse game data and cache it locally."""
    if cache_file.exists() and not refresh:
        return pd.read_csv(cache_file, low_memory=False)

    games = pd.read_csv(url, low_memory=False)
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    games.to_csv(cache_file, index=False)
    return games
