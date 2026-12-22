
import json
import pandas as pd
from collections import defaultdict

STATS_FILE = "data/champions_shanghai_stats.json"
RANKINGS_FILE = "data/team_performance_rankings.csv"

print("Loading original tournament data...")

with open(STATS_FILE, "r", encoding="utf-8") as f:
    stats_data = json.load(f)

rankings = pd.read_csv(RANKINGS_FILE)

# Independently rebuild team statistics from the original data.
teams = defaultdict(lambda: {
    "matches_played": 0,
    "matches_won": 0,
    "maps_played": 0,
    "maps_won": 0,
    "total_kills": 0,
    "total_deaths": 0,
    "rounds_won": 0,
    "rounds_played": 0
})

total_matches = 0
total_maps = 0
map_round_errors = []

for match_id, match_data in stats_data.items():
    statistics = match_data["statistics"]
    total_matches += 1

    # Series-level statistics.
    for team in statistics["teams"]:
        name = team["name"]
        record = teams[name]

        record["matches_played"] += 1
        record["matches_won"] += int(team["won"])
        record["total_kills"] += team["kills"]
        record["total_deaths"] += team["deaths"]

    # Map-level statistics.
    for game in statistics["games"]:
        total_maps += 1
        game_teams = game["teams"]

        if len(game_teams) != 2:
            map_round_errors.append(
                f"Match {match_id}, map {game['sequenceNumber']}: "
                f"expected 2 teams, found {len(game_teams)}"
            )
            continue

        map_rounds = sum(team["score"] for team in game_teams)

        if map_rounds <= 0:
            map_round_errors.append(
                f"Match {match_id}, map {game['sequenceNumber']}: "
                f"invalid round total {map_rounds}"
            )

        for team in game_teams:
            name = team["name"]
            record = teams[name]

            record["maps_played"] += 1
            record["maps_won"] += int(team["won"])
            record["rounds_won"] += team["score"]
            record["rounds_played"] += map_rounds

        # The two map scores should equal the map's total rounds.
        if sum(team["score"] for team in game_teams) != map_rounds:
            map_round_errors.append(
                f"Match {match_id}, map {game['sequenceNumber']}: "
                "round scores do not add up"
            )

# Calculate independent metrics.
for name, record in teams.items():
    record["match_win_rate"] = (
        record["matches_won"] / record["matches_played"] * 100
    )
    record["map_win_rate"] = (
        record["maps_won"] / record["maps_played"] * 100
    )
    record["team_kd"] = (
        record["total_kills"] / record["total_deaths"]
        if record["total_deaths"] else 0
    )
    record["round_win_rate"] = (
        record["rounds_won"] / record["rounds_played"] * 100
    )

# Compare the independent calculations with the ranking CSV.
print("\nVALIDATING TEAM TOTALS")
print("=" * 75)

checks = [
    "matches_played",
    "matches_won",
    "match_win_rate",
    "maps_played",
    "maps_won",
    "map_win_rate",
    "total_kills",
    "total_deaths",
    "team_kd",
    "rounds_won",
    "rounds_played",
    "round_win_rate"
]

mismatches = []

csv_teams = set(rankings["team"])
raw_teams = set(teams.keys())

if csv_teams != raw_teams:
    print("TEAM LIST MISMATCH")
    print("Missing from CSV:", sorted(raw_teams - csv_teams))
    print("Extra in CSV:", sorted(csv_teams - raw_teams))

for _, row in rankings.iterrows():
    name = row["team"]

    if name not in teams:
        mismatches.append(f"{name}: team missing from original data")
        continue

    original = teams[name]

    for column in checks:
        expected = original[column]
        actual = row[column]

        # Account for the CSV's displayed rounding.
        if column in ["match_win_rate", "map_win_rate", "round_win_rate"]:
            valid = round(expected, 2) == round(actual, 2)
        elif column == "team_kd":
            valid = round(expected, 3) == round(actual, 3)
        else:
            valid = expected == actual

        if not valid:
            mismatches.append(
                f"{name} | {column} | CSV: {actual} | "
                f"Recalculated: {expected}"
            )

print(f"Teams checked: {len(rankings)}")
print(f"Metrics checked per team: {len(checks)}")
print(f"Total comparisons: {len(rankings) * len(checks)}")
print(f"Mismatches: {len(mismatches)}")

if mismatches:
    print("\nMISMATCH DETAILS:")
    for error in mismatches:
        print("-", error)
else:
    print("All team metrics match the original tournament data.")

# Validate tournament-wide totals.
print("\nTOURNAMENT-WIDE TOTALS")
print("=" * 75)

matches_played_total = sum(
    t["matches_played"] for t in teams.values()
)
maps_played_total = sum(
    t["maps_played"] for t in teams.values()
)
rounds_played_total = sum(
    t["rounds_played"] for t in teams.values()
)
rounds_won_total = sum(
    t["rounds_won"] for t in teams.values()
)

unique_map_rounds = rounds_played_total // 2

print(f"Matches in original data: {total_matches}")
print(f"Team match appearances: {matches_played_total}")
print(f"Maps in original data: {total_maps}")
print(f"Team map appearances: {maps_played_total}")
print(f"Total team rounds played: {rounds_played_total}")
print(f"Total team rounds won: {rounds_won_total}")
print(f"Unique map rounds: {unique_map_rounds}")

print("\nEXPECTED TOTALS")
print(f"Match appearances: {total_matches * 2}")
print(f"Map appearances: {total_maps * 2}")

# Validate map score consistency.
print("\nMAP ROUND VALIDATION")
print("=" * 75)

if map_round_errors:
    print(f"Map errors found: {len(map_round_errors)}")
    for error in map_round_errors:
        print("-", error)
else:
    print("All maps have valid two-team round totals.")

if rounds_won_total == unique_map_rounds:
    print("PASS: Total rounds won equals total rounds across all maps.")
else:
    print("FAIL: Total rounds won does not equal unique map rounds.")

if rounds_played_total == unique_map_rounds * 2:
    print("PASS: Team round appearances are consistent.")
else:
    print("FAIL: Team round appearances are inconsistent.")

# Final summary.
print("\nFINAL VALIDATION")
print("=" * 75)

passed = (
    not mismatches
    and not map_round_errors
    and csv_teams == raw_teams
    and matches_played_total == total_matches * 2
    and maps_played_total == total_maps * 2
    and rounds_won_total == unique_map_rounds
    and rounds_played_total == unique_map_rounds * 2
)

if passed:
    print("SUCCESS: All team ranking calculations passed validation.")
else:
    print("WARNING: One or more validation checks failed.")
