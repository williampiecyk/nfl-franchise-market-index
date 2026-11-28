import pandas as pd

from finalproject import market


def test_market_signal_rewards_recent_improvement():
    assert market.market_signal(all_time_score=35, recent_score=70) == "Buy"


def test_market_signal_flags_declining_legacy_team():
    assert market.market_signal(all_time_score=80, recent_score=45) == "Sell"


def test_star_wars_classification_rebel_rising():
    assert market.star_wars_classification(all_time_score=40, recent_score=70) == "Rebel Rising"


def test_games_to_team_games_creates_two_rows_per_game():
    games = pd.DataFrame(
        [
            {
                "season": 2025,
                "game_type": "REG",
                "home_team": "DET",
                "away_team": "GB",
                "home_score": 28,
                "away_score": 21,
            }
        ]
    )

    team_games = market.games_to_team_games(games)

    assert len(team_games) == 2
    assert set(team_games["team_abbr"]) == {"DET", "GB"}
    assert team_games.loc[team_games["team_abbr"].eq("DET"), "win"].iloc[0] == 1


def test_games_to_team_games_normalizes_relocated_team_codes():
    games = pd.DataFrame(
        [
            {"season": 2016, "game_type": "REG", "home_team": "LA",
             "away_team": "OAK", "home_score": 10, "away_score": 17},
            {"season": 2015, "game_type": "REG", "home_team": "STL",
             "away_team": "SD", "home_score": 24, "away_score": 20},
        ]
    )

    team_games = market.games_to_team_games(games)

    assert set(team_games["team_abbr"]) == {"LAR", "LV", "LAC"}


def test_build_market_index_includes_all_32_teams():
    from finalproject import data

    index = market.build_market_index(
        data.load_all_time_records(), data.load_nflverse_games()
    )

    assert len(index) == 32
    assert "Los Angeles Rams" in set(index["team"])
