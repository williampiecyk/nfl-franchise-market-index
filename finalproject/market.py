import pandas as pd


# nflverse uses "LA" for the Rams and keeps old codes for relocated franchises.
# Map them all to the current abbreviations used in the all-time records table.
TEAM_ABBR_FIXES = {
    "LA": "LAR",
    "STL": "LAR",
    "OAK": "LV",
    "SD": "LAC",
}


def normalize_team_abbr(series: pd.Series) -> pd.Series:
    """Map nflverse and relocated-franchise codes to current team abbreviations."""
    return series.replace(TEAM_ABBR_FIXES)


def min_max_score(series: pd.Series) -> pd.Series:
    """Scale a numeric series from 0 to 100."""
    values = pd.to_numeric(series, errors="coerce")
    minimum = values.min()
    maximum = values.max()
    if pd.isna(minimum) or pd.isna(maximum) or minimum == maximum:
        return pd.Series([50.0] * len(values), index=values.index)
    return ((values - minimum) / (maximum - minimum)) * 100


def games_to_team_games(games: pd.DataFrame) -> pd.DataFrame:
    """Convert one-row-per-game data into one-row-per-team-game data."""
    required = {"season", "game_type", "home_team", "away_team", "home_score", "away_score"}
    missing = required - set(games.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    regular = games[games["game_type"].eq("REG")].copy()
    regular["home_team"] = normalize_team_abbr(regular["home_team"])
    regular["away_team"] = normalize_team_abbr(regular["away_team"])
    home = pd.DataFrame(
        {
            "season": regular["season"],
            "team_abbr": regular["home_team"],
            "opponent": regular["away_team"],
            "points_for": regular["home_score"],
            "points_against": regular["away_score"],
        }
    )
    away = pd.DataFrame(
        {
            "season": regular["season"],
            "team_abbr": regular["away_team"],
            "opponent": regular["home_team"],
            "points_for": regular["away_score"],
            "points_against": regular["home_score"],
        }
    )
    team_games = pd.concat([home, away], ignore_index=True).dropna(
        subset=["points_for", "points_against"]
    )
    team_games["win"] = (team_games["points_for"] > team_games["points_against"]).astype(int)
    team_games["loss"] = (team_games["points_for"] < team_games["points_against"]).astype(int)
    team_games["tie"] = (team_games["points_for"] == team_games["points_against"]).astype(int)
    team_games["point_diff"] = team_games["points_for"] - team_games["points_against"]
    return team_games


def recent_team_summary(team_games: pd.DataFrame, recent_seasons: int = 5) -> pd.DataFrame:
    """Summarize recent team performance from team-game rows."""
    last_season = int(team_games["season"].max())
    first_recent_season = last_season - recent_seasons + 1
    recent = team_games[team_games["season"].between(first_recent_season, last_season)].copy()

    summary = recent.groupby("team_abbr").agg(
        recent_wins=("win", "sum"),
        recent_losses=("loss", "sum"),
        recent_ties=("tie", "sum"),
        recent_games=("team_abbr", "size"),
        recent_point_diff=("point_diff", "sum"),
        avg_points_for=("points_for", "mean"),
        avg_points_against=("points_against", "mean"),
    )
    summary["recent_win_pct"] = (
        summary["recent_wins"] + 0.5 * summary["recent_ties"]
    ) / summary["recent_games"]
    summary["recent_point_diff_per_game"] = (
        summary["recent_point_diff"] / summary["recent_games"]
    )
    return summary.reset_index()


def build_market_index(
    all_time_records: pd.DataFrame,
    games: pd.DataFrame,
    all_time_weight: float = 0.60,
    recent_weight: float = 0.40,
    recent_seasons: int = 5,
) -> pd.DataFrame:
    """Build the final franchise market index table."""
    team_games = games_to_team_games(games)
    recent = recent_team_summary(team_games, recent_seasons=recent_seasons)
    index = all_time_records.merge(recent, on="team_abbr", how="inner")

    index["all_time_score"] = min_max_score(index["all_time_win_pct"])
    recent_win_score = min_max_score(index["recent_win_pct"])
    recent_diff_score = min_max_score(index["recent_point_diff_per_game"])
    index["recent_score"] = (recent_win_score * 0.65) + (recent_diff_score * 0.35)
    index["momentum"] = index["recent_score"] - index["all_time_score"]
    index["market_score"] = (
        index["all_time_score"] * all_time_weight
        + index["recent_score"] * recent_weight
    )
    index["market_signal"] = index.apply(
        lambda row: market_signal(row["all_time_score"], row["recent_score"]), axis=1
    )
    index["classification"] = index.apply(
        lambda row: star_wars_classification(row["all_time_score"], row["recent_score"]),
        axis=1,
    )
    return index.sort_values("market_score", ascending=False).reset_index(drop=True)


def market_signal(all_time_score: float, recent_score: float) -> str:
    """Return a market-style signal based on legacy strength and momentum."""
    momentum = recent_score - all_time_score
    if all_time_score >= 75 and recent_score >= 75:
        return "Blue Chip"
    if momentum >= 15 and recent_score >= 55:
        return "Buy"
    if (momentum <= -20 and recent_score < 60) or momentum <= -35:
        return "Sell"
    if recent_score < 35 and all_time_score < 45:
        return "Speculative"
    return "Hold"


def star_wars_classification(all_time_score: float, recent_score: float) -> str:
    """Classify a team using Star Wars-inspired franchise archetypes."""
    momentum = recent_score - all_time_score
    if all_time_score >= 75 and recent_score >= 75:
        return "Jedi Dynasty"
    if all_time_score >= 65 and recent_score < 60 and momentum <= -20:
        return "Fallen Order"
    if momentum >= 15 and recent_score >= 60:
        return "Rebel Rising"
    if all_time_score < 45 and recent_score < 45:
        return "Outer Rim Rebuild"
    if recent_score >= 70:
        return "Mandalorian Wild Card"
    return "Republic Middle Class"
