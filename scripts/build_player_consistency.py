
import json
import csv
import statistics
from pathlib import Path
from collections import defaultdict

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "data" / "champions_shanghai_round_details.json"
OUTPUT_FILE = BASE_DIR / "data" / "player_consistency.csv"

# Load round-level match data
with open(INPUT_FILE, "r", encoding="utf-8") as file:
    matches = json.load(file)

# First, aggregate round statistics into individual map appearances.
map_appearances = defaultdict(lambda: {
    "team": "",
    "player": "",
    "match_id": "",
    "map": "",
    "kills": 0,
    "deaths": 0
})

for match_id, match_data in matches.items():
    games = match_data.get("games", [])

    for game in games:
        game_number = game.get("sequenceNumber")
        map_name = game.get("map", {}).get("name", "Unknown")

        for segment in game.get("segments", []):
            for team_data in segment.get("teams", []):
                team_name = team_data.get("name", "Unknown")

                for player_data in team_data.get("players", []):
                    player_name = player_data.get("name", "Unknown")

                    key = (
                        match_id,
                        game_number,
                        team_name,
                        player_name
                    )

                    record = map_appearances[key]
                    record["team"] = team_name
                    record["player"] = player_name
                    record["match_id"] = match_id
                    record["map"] = map_name
                    record["kills"] += player_data.get("kills", 0) or 0
                    record["deaths"] += player_data.get("deaths", 0) or 0

# Aggregate individual map appearances by player.
players = defaultdict(lambda: {
    "kills_by_map": [],
    "deaths_by_map": [],
    "map_kd_values": [],
    "matches": set(),
    "total_kills": 0,
    "total_deaths": 0
})

for (match_id, game_number, team_name, player_name), record in map_appearances.items():
    key = (team_name, player_name)
    player = players[key]

    kills = record["kills"]
    deaths = record["deaths"]

    player["kills_by_map"].append(kills)
    player["deaths_by_map"].append(deaths)
    player["total_kills"] += kills
    player["total_deaths"] += deaths
    player["matches"].add(match_id)

    if deaths > 0:
        player["map_kd_values"].append(kills / deaths)
    else:
        player["map_kd_values"].append(None)

# Build consistency results.
results = []

for (team_name, player_name), data in players.items():
    kills_list = data["kills_by_map"]
    deaths_list = data["deaths_by_map"]

    maps_played = len(kills_list)
    total_kills = data["total_kills"]
    total_deaths = data["total_deaths"]

    kd_ratio = (
        total_kills / total_deaths
        if total_deaths > 0
        else None
    )

    average_kills = statistics.mean(kills_list)
    median_kills = statistics.median(kills_list)
    standard_deviation = statistics.pstdev(kills_list)

    maps_20_plus = sum(1 for kills in kills_list if kills >= 20)

    maps_above_1_kd = sum(
        1 for kd in data["map_kd_values"]
        if kd is not None and kd > 1.0
    )

    maps_with_valid_kd = sum(
        1 for kd in data["map_kd_values"]
        if kd is not None
    )

    kd_above_1_percentage = (
        maps_above_1_kd / maps_with_valid_kd * 100
        if maps_with_valid_kd > 0
        else 0
    )

    results.append({
        "player": player_name,
        "team": team_name,
        "matches_played": len(data["matches"]),
        "maps_played": maps_played,
        "total_kills": total_kills,
        "total_deaths": total_deaths,
        "overall_kd": round(kd_ratio, 3) if kd_ratio is not None else "",
        "average_kills_per_map": round(average_kills, 2),
        "median_kills_per_map": round(median_kills, 2),
        "highest_kills_on_map": max(kills_list),
        "lowest_kills_on_map": min(kills_list),
        "kill_standard_deviation": round(standard_deviation, 2),
        "maps_with_20_plus_kills": maps_20_plus,
        "maps_with_kd_above_1": maps_above_1_kd,
        "maps_with_valid_kd": maps_with_valid_kd,
        "percentage_maps_kd_above_1": round(kd_above_1_percentage, 2)
    })

# Sort CSV by average kills per map.
results.sort(
    key=lambda row: row["average_kills_per_map"],
    reverse=True
)

# Save CSV.
if results:
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )
        writer.writeheader()
        writer.writerows(results)

# Display leaderboard, excluding players with fewer than 5 maps.
eligible_players = [
    player for player in results
    if player["maps_played"] >= 5
]

eligible_players.sort(
    key=lambda row: row["average_kills_per_map"],
    reverse=True
)

print("\nPLAYER CONSISTENCY ANALYSIS")
print("=" * 105)
print(f"Unique players: {len(results)}")
print(f"Players with at least 5 maps: {len(eligible_players)}")
print(f"Individual map appearances analyzed: {len(map_appearances)}")

print("\nTOP 10 PLAYERS BY AVERAGE KILLS PER MAP")
print("-" * 105)

print(
    f"{'Rank':<5}"
    f"{'Player':<17}"
    f"{'Team':<23}"
    f"{'Maps':>6}"
    f"{'Avg Kills':>12}"
    f"{'Median':>9}"
    f"{'Std Dev':>10}"
    f"{'20+ Kills':>11}"
)

for rank, player in enumerate(eligible_players[:10], start=1):
    print(
        f"{rank:<5}"
        f"{player['player']:<17}"
        f"{player['team']:<23}"
        f"{player['maps_played']:>6}"
        f"{player['average_kills_per_map']:>12.2f}"
        f"{player['median_kills_per_map']:>9.2f}"
        f"{player['kill_standard_deviation']:>10.2f}"
        f"{player['maps_with_20_plus_kills']:>11}"
    )

print("\nCSV saved to:")
print(OUTPUT_FILE)
