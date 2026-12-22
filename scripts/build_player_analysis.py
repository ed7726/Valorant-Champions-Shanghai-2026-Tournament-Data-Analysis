
import csv
import json
from collections import defaultdict
from pathlib import Path


# --------------------------------------------------
# Files
# --------------------------------------------------

ROUND_FILE = Path("data/champions_shanghai_round_details.json")

OUTPUT_DIR = Path("data")

OVERALL_OUTPUT = OUTPUT_DIR / "player_performance.csv"
MAP_OUTPUT = OUTPUT_DIR / "player_map_performance_detailed.csv"
GAME_OUTPUT = OUTPUT_DIR / "player_single_map_games.csv"


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def number(value):
    try:
        return int(value or 0)
    except (ValueError, TypeError):
        return 0


def kd_ratio(kills, deaths):
    if deaths == 0:
        return ""

    return round(kills / deaths, 2)


def save_csv(path, rows, columns):

    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Created: {path} ({len(rows)} rows)")


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    if not ROUND_FILE.exists():
        print(f"ERROR: Could not find {ROUND_FILE}")
        return

    with open(ROUND_FILE, "r", encoding="utf-8") as file:
        round_data = json.load(file)

    print(f"Loaded {len(round_data)} matches.")

    # Overall player statistics.
    overall = defaultdict(lambda: {
        "kills": 0,
        "deaths": 0,
        "rounds_played": 0,
        "maps": set(),
        "matches": set()
    })

    # Player statistics broken down by map.
    by_map = defaultdict(lambda: {
        "kills": 0,
        "deaths": 0,
        "rounds_played": 0,
        "matches": set(),
        "map_appearances": set()
    })

    # Statistics for each individual map appearance.
    game_stats = defaultdict(lambda: {
        "kills": 0,
        "deaths": 0,
        "rounds_played": 0
    })

    # --------------------------------------------------
    # Process matches, maps, and rounds
    # --------------------------------------------------

    for match_id, match in round_data.items():

        for game in match.get("games", []):

            game_number = game.get("sequenceNumber")
            map_name = (game.get("map") or {}).get("name", "unknown").lower()

            game_key = (match_id, game_number)

            for segment in game.get("segments") or []:

                for team in segment.get("teams") or []:

                    team_name = team.get("name", "Unknown")

                    for player in team.get("players") or []:

                        player_name = player.get("name", "Unknown")
                        player_key = (team_name, player_name)

                        kills = number(player.get("kills"))
                        deaths = number(player.get("deaths"))

                        # Overall player totals.
                        record = overall[player_key]

                        record["kills"] += kills
                        record["deaths"] += deaths
                        record["rounds_played"] += 1
                        record["maps"].add(game_key)
                        record["matches"].add(match_id)

                        # Player performance by map.
                        map_record = by_map[
                            (team_name, player_name, map_name)
                        ]

                        map_record["kills"] += kills
                        map_record["deaths"] += deaths
                        map_record["rounds_played"] += 1
                        map_record["matches"].add(match_id)
                        map_record["map_appearances"].add(game_key)

                        # Individual map appearance.
                        game_record = game_stats[
                            (team_name, player_name, match_id,
                             game_number, map_name)
                        ]

                        game_record["kills"] += kills
                        game_record["deaths"] += deaths
                        game_record["rounds_played"] += 1

    # --------------------------------------------------
    # Overall player leaderboard
    # --------------------------------------------------

    overall_rows = []

    for (team_name, player_name), record in overall.items():

        kills = record["kills"]
        deaths = record["deaths"]
        rounds = record["rounds_played"]
        maps_played = len(record["maps"])

        overall_rows.append({
            "player": player_name,
            "team": team_name,
            "matches_played": len(record["matches"]),
            "maps_played": maps_played,
            "rounds_played": rounds,
            "kills": kills,
            "deaths": deaths,
            "kd_ratio": kd_ratio(kills, deaths),
            "kills_per_round": round(kills / rounds, 3)
            if rounds else 0,
            "average_kills_per_map": round(kills / maps_played, 2)
            if maps_played else 0
        })

    overall_rows.sort(
        key=lambda row: row["kills"],
        reverse=True
    )

    for rank, row in enumerate(overall_rows, start=1):
        row["rank"] = rank

    save_csv(
        OVERALL_OUTPUT,
        overall_rows,
        [
            "rank",
            "player",
            "team",
            "matches_played",
            "maps_played",
            "rounds_played",
            "kills",
            "deaths",
            "kd_ratio",
            "kills_per_round",
            "average_kills_per_map"
        ]
    )

    # --------------------------------------------------
    # Player performance by map
    # --------------------------------------------------

    map_rows = []

    for (team_name, player_name, map_name), record in by_map.items():

        kills = record["kills"]
        deaths = record["deaths"]
        rounds = record["rounds_played"]
        maps_played = len(record["map_appearances"])

        map_rows.append({
            "player": player_name,
            "team": team_name,
            "map": map_name,
            "maps_played": maps_played,
            "matches_played": len(record["matches"]),
            "rounds_played": rounds,
            "kills": kills,
            "deaths": deaths,
            "kd_ratio": kd_ratio(kills, deaths),
            "kills_per_round": round(kills / rounds, 3)
            if rounds else 0,
            "average_kills_per_map": round(kills / maps_played, 2)
            if maps_played else 0
        })

    map_rows.sort(
        key=lambda row: (row["map"], -row["kills"])
    )

    save_csv(
        MAP_OUTPUT,
        map_rows,
        [
            "player",
            "team",
            "map",
            "maps_played",
            "matches_played",
            "rounds_played",
            "kills",
            "deaths",
            "kd_ratio",
            "kills_per_round",
            "average_kills_per_map"
        ]
    )

    # --------------------------------------------------
    # Individual map performances
    # --------------------------------------------------

    game_rows = []

    for (
        team_name,
        player_name,
        match_id,
        game_number,
        map_name
    ), record in game_stats.items():

        kills = record["kills"]
        deaths = record["deaths"]
        rounds = record["rounds_played"]

        game_rows.append({
            "player": player_name,
            "team": team_name,
            "match_id": match_id,
            "game": game_number,
            "map": map_name,
            "rounds_played": rounds,
            "kills": kills,
            "deaths": deaths,
            "kd_ratio": kd_ratio(kills, deaths),
            "kills_per_round": round(kills / rounds, 3)
            if rounds else 0
        })

    game_rows.sort(
        key=lambda row: row["kills"],
        reverse=True
    )

    for rank, row in enumerate(game_rows, start=1):
        row["rank"] = rank

    save_csv(
        GAME_OUTPUT,
        game_rows,
        [
            "rank",
            "player",
            "team",
            "match_id",
            "game",
            "map",
            "rounds_played",
            "kills",
            "deaths",
            "kd_ratio",
            "kills_per_round"
        ]
    )

    # --------------------------------------------------
    # Print top 10 players
    # --------------------------------------------------

    print("\n-----------------------------------")
    print("TOP 10 PLAYERS BY KILLS")
    print("-----------------------------------")

    print(
        f"{'Rank':<6}"
        f"{'Player':<20}"
        f"{'Team':<20}"
        f"{'Kills':<8}"
        f"{'Deaths':<8}"
        f"{'K/D':<8}"
        f"{'K/R':<8}"
    )

    for row in overall_rows[:10]:

        print(
            f"{row['rank']:<6}"
            f"{row['player']:<20}"
            f"{row['team']:<20}"
            f"{row['kills']:<8}"
            f"{row['deaths']:<8}"
            f"{row['kd_ratio']!s:<8}"
            f"{row['kills_per_round']:<8}"
        )

    # --------------------------------------------------
    # Print top 10 individual map performances
    # --------------------------------------------------

    print("\n-----------------------------------")
    print("TOP 10 INDIVIDUAL MAP PERFORMANCES")
    print("-----------------------------------")

    print(
        f"{'Rank':<6}"
        f"{'Player':<20}"
        f"{'Team':<20}"
        f"{'Map':<12}"
        f"{'Kills':<8}"
        f"{'Deaths':<8}"
        f"{'K/D':<8}"
    )

    for row in game_rows[:10]:

        print(
            f"{row['rank']:<6}"
            f"{row['player']:<20}"
            f"{row['team']:<20}"
            f"{row['map']:<12}"
            f"{row['kills']:<8}"
            f"{row['deaths']:<8}"
            f"{row['kd_ratio']!s:<8}"
        )

    # --------------------------------------------------
    # Final report
    # --------------------------------------------------

    print("\n-----------------------------------")
    print("PLAYER ANALYSIS COMPLETE")
    print("-----------------------------------")

    print(f"Unique players: {len(overall_rows)}")
    print(f"Player/map combinations: {len(map_rows)}")
    print(f"Individual map performances: {len(game_rows)}")

    print("\nOutput files:")
    print(OVERALL_OUTPUT)
    print(MAP_OUTPUT)
    print(GAME_OUTPUT)


if __name__ == "__main__":
    main()
