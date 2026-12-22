
import json
from pathlib import Path

import pandas as pd

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

STATS_FILE = BASE_DIR / "data" / "champions_shanghai_stats.json"
IMPACT_FILE = BASE_DIR / "data" / "player_impact_scores.csv"

OUTPUT_FILE = BASE_DIR / "data" / "team_performance_rankings.csv"

# Category weights
WEIGHTS = {
    "match_win_rate": 0.30,
    "map_win_rate": 0.25,
    "team_kd": 0.15,
    "average_player_impact": 0.20,
    "round_win_rate": 0.10
}


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def percentile_scores(series):
    return series.rank(pct=True, method="average") * 100


print("Loading tournament data...")

stats_data = load_json(STATS_FILE)
impact_df = pd.read_csv(IMPACT_FILE)

# Initialize team statistics.
teams = {}


def get_team(team_name):
    if team_name not in teams:
        teams[team_name] = {
            "matches_played": 0,
            "matches_won": 0,
            "maps_played": 0,
            "maps_won": 0,
            "total_kills": 0,
            "total_deaths": 0,
            "rounds_won": 0,
            "rounds_played": 0
        }

    return teams[team_name]


# Process match, map, kill, death, and round results.
for match_id, match_data in stats_data.items():

    statistics = match_data.get("statistics", {})

    if not statistics:
        print(f"Warning: No statistics found for match {match_id}")
        continue

    # Series-level match results.
    for team_data in statistics.get("teams", []):

        team_name = team_data.get("name", "Unknown")
        team = get_team(team_name)

        team["matches_played"] += 1

        if team_data.get("won", False):
            team["matches_won"] += 1

        # Series-level kills and deaths.
        team["total_kills"] += team_data.get("kills", 0) or 0
        team["total_deaths"] += team_data.get("deaths", 0) or 0

    # Individual map results and round scores.
    for game in statistics.get("games", []):

        game_teams = game.get("teams", [])

        if len(game_teams) != 2:
            continue

        # Total rounds played in this map.
        map_total_rounds = sum(
            team_data.get("score", 0) or 0
            for team_data in game_teams
        )

        for team_data in game_teams:

            team_name = team_data.get("name", "Unknown")
            team = get_team(team_name)

            team["maps_played"] += 1

            if team_data.get("won", False):
                team["maps_won"] += 1

            # A team's map score is the number of rounds it won.
            rounds_won = team_data.get("score", 0) or 0

            team["rounds_won"] += rounds_won
            team["rounds_played"] += map_total_rounds


# Calculate individual team statistics.
results = []

for team_name, data in teams.items():

    matches_played = data["matches_played"]
    maps_played = data["maps_played"]

    match_win_rate = (
        data["matches_won"] / matches_played * 100
        if matches_played else 0
    )

    map_win_rate = (
        data["maps_won"] / maps_played * 100
        if maps_played else 0
    )

    team_kd = (
        data["total_kills"] / data["total_deaths"]
        if data["total_deaths"] else 0
    )

    round_win_rate = (
        data["rounds_won"] / data["rounds_played"] * 100
        if data["rounds_played"] else 0
    )

    results.append({
        "team": team_name,
        "matches_played": matches_played,
        "matches_won": data["matches_won"],
        "match_win_rate": round(match_win_rate, 2),
        "maps_played": maps_played,
        "maps_won": data["maps_won"],
        "map_win_rate": round(map_win_rate, 2),
        "total_kills": data["total_kills"],
        "total_deaths": data["total_deaths"],
        "team_kd": round(team_kd, 3),
        "rounds_won": data["rounds_won"],
        "rounds_played": data["rounds_played"],
        "round_win_rate": round(round_win_rate, 2)
    })

df = pd.DataFrame(results)

# Calculate average Player Impact Score for each team.
# Include ALL players, not just those with 5+ maps.
team_impact = (
    impact_df.groupby("team")["player_impact_score"]
    .mean()
    .reset_index()
    .rename(columns={
        "player_impact_score": "average_player_impact"
    })
)

df = df.merge(team_impact, on="team", how="left")

# Verify every team has player impact data.
missing_teams = df.loc[
    df["average_player_impact"].isna(), "team"
].tolist()

if missing_teams:
    raise ValueError(
        "Missing player impact scores for: "
        + ", ".join(missing_teams)
    )

# Calculate percentile scores for each category.
df["score_match_win_rate"] = percentile_scores(
    df["match_win_rate"]
)

df["score_map_win_rate"] = percentile_scores(
    df["map_win_rate"]
)

df["score_team_kd"] = percentile_scores(
    df["team_kd"]
)

df["score_average_player_impact"] = percentile_scores(
    df["average_player_impact"]
)

df["score_round_win_rate"] = percentile_scores(
    df["round_win_rate"]
)

# Calculate weighted team performance score.
df["team_performance_score"] = (
    df["score_match_win_rate"] * WEIGHTS["match_win_rate"]
    + df["score_map_win_rate"] * WEIGHTS["map_win_rate"]
    + df["score_team_kd"] * WEIGHTS["team_kd"]
    + df["score_average_player_impact"] * WEIGHTS["average_player_impact"]
    + df["score_round_win_rate"] * WEIGHTS["round_win_rate"]
)

df["team_performance_score"] = (
    df["team_performance_score"].round(2)
)

# Sort and assign ranks.
df = df.sort_values(
    "team_performance_score",
    ascending=False
).reset_index(drop=True)

df.insert(0, "rank", range(1, len(df) + 1))

# Save results.
df.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

# Display rankings.
print("\nTEAM PERFORMANCE RANKINGS")
print("=" * 115)

print(f"Teams analyzed: {len(df)}")
print(f"Matches analyzed: {len(stats_data)}")
print(f"Total maps analyzed: {df['maps_played'].sum() // 2}")

print("\nCATEGORY WEIGHTS")
print("-" * 50)

for category, weight in WEIGHTS.items():
    print(f"{category:<28} {weight * 100:>5.0f}%")

print("\nTEAM LEADERBOARD")
print("-" * 115)

print(
    f"{'Rank':<6}"
    f"{'Team':<24}"
    f"{'Matches':>9}"
    f"{'Match W%':>11}"
    f"{'Maps W%':>10}"
    f"{'Team K/D':>11}"
    f"{'Round W%':>11}"
    f"{'Player Impact':>15}"
    f"{'Score':>10}"
)

for _, row in df.iterrows():

    print(
        f"{int(row['rank']):<6}"
        f"{row['team']:<24}"
        f"{int(row['matches_played']):>9}"
        f"{row['match_win_rate']:>11.2f}"
        f"{row['map_win_rate']:>10.2f}"
        f"{row['team_kd']:>11.3f}"
        f"{row['round_win_rate']:>11.2f}"
        f"{row['average_player_impact']:>15.2f}"
        f"{row['team_performance_score']:>10.2f}"
    )

print("\nCSV saved to:")
print(OUTPUT_FILE)
