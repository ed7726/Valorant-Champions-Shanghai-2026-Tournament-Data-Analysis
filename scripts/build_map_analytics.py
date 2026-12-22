
import csv
import json
from collections import defaultdict
from pathlib import Path


# --------------------------------------------------
# Files
# --------------------------------------------------

STATS_FILE = Path("data/champions_shanghai_stats.json")
ROUND_FILE = Path("data/champions_shanghai_round_details.json")

OUTPUT_DIR = Path("data")


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def save_csv(filename, rows, columns):
    output_path = OUTPUT_DIR / filename

    with open(output_path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Created: {output_path} ({len(rows)} rows)")


def safe_number(value):
    try:
        return int(value or 0)
    except (ValueError, TypeError):
        return 0


def get_map_name(game):
    map_data = game.get("map") or {}
    return map_data.get("name", "unknown").lower()


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    if not STATS_FILE.exists() or not ROUND_FILE.exists():
        print("ERROR: One or both input JSON files are missing.")
        return

    with open(STATS_FILE, "r", encoding="utf-8") as file:
        stats_data = json.load(file)

    with open(ROUND_FILE, "r", encoding="utf-8") as file:
        round_data = json.load(file)

    print(f"Loaded {len(stats_data)} matches from match statistics.")
    print(f"Loaded {len(round_data)} matches from round details.")

    # Aggregation dictionaries.
    map_stats = defaultdict(lambda: {
        "maps_played": 0,
        "total_rounds": 0
    })

    team_map_stats = defaultdict(lambda: {
        "maps_played": 0,
        "wins": 0,
        "losses": 0,
        "rounds_won": 0,
        "rounds_lost": 0
    })

    player_map_stats = defaultdict(lambda: {
        "kills": 0,
        "deaths": 0,
        "rounds_played": 0
    })

    missing_games = 0
    processed_games = 0

    # --------------------------------------------------
    # Process every match
    # --------------------------------------------------

    for match_id, match_round_data in round_data.items():

        original_match = stats_data.get(match_id)

        if original_match is None:
            print(f"WARNING: Match {match_id} missing from statistics.")
            continue

        statistics = original_match.get("statistics", {})
        original_games = statistics.get("games", [])

        # Match original game-level statistics by game number.
        original_game_lookup = {
            game.get("sequenceNumber"): game
            for game in original_games
        }

        for game in match_round_data.get("games", []):

            map_name = get_map_name(game)

            if map_name == "unknown":
                print(f"WARNING: Unknown map in match {match_id}.")

            game_number = game.get("sequenceNumber")
            original_game = original_game_lookup.get(game_number)

            if original_game is None:
                print(
                    f"WARNING: No original game statistics for "
                    f"match {match_id}, game {game_number}."
                )
                missing_games += 1
                continue

            segments = game.get("segments") or []
            total_rounds = len(segments)

            processed_games += 1

            # ------------------------------------------
            # Map statistics
            # ------------------------------------------

            map_stats[map_name]["maps_played"] += 1
            map_stats[map_name]["total_rounds"] += total_rounds

            # ------------------------------------------
            # Team map statistics
            # ------------------------------------------

            game_teams = original_game.get("teams", [])

            for team in game_teams:

                team_name = team.get("name", "Unknown")

                key = (team_name, map_name)
                record = team_map_stats[key]

                record["maps_played"] += 1

                rounds = safe_number(team.get("score"))
                record["rounds_won"] += rounds

                # Determine map result from the API's won field.
                won = team.get("won")

                if won is True:
                    record["wins"] += 1
                elif won is False:
                    record["losses"] += 1

            # Calculate rounds lost using the opposing team's score.
            if len(game_teams) == 2:
                team_a = game_teams[0]
                team_b = game_teams[1]

                team_a_key = (team_a.get("name", "Unknown"), map_name)
                team_b_key = (team_b.get("name", "Unknown"), map_name)

                team_map_stats[team_a_key]["rounds_lost"] += safe_number(
                    team_b.get("score")
                )

                team_map_stats[team_b_key]["rounds_lost"] += safe_number(
                    team_a.get("score")
                )

            # ------------------------------------------
            # Player map statistics
            # ------------------------------------------

            for segment in segments:

                segment_teams = segment.get("teams") or []

                for team in segment_teams:

                    for player in team.get("players") or []:

                        player_name = player.get("name", "Unknown")

                        key = (player_name, map_name)
                        record = player_map_stats[key]

                        record["kills"] += safe_number(
                            player.get("kills")
                        )

                        record["deaths"] += safe_number(
                            player.get("deaths")
                        )

                        record["rounds_played"] += 1

    # --------------------------------------------------
    # Build map summary CSV
    # --------------------------------------------------

    map_rows = []

    for map_name, record in sorted(map_stats.items()):

        maps_played = record["maps_played"]
        total_rounds = record["total_rounds"]

        map_rows.append({
            "map": map_name,
            "maps_played": maps_played,
            "total_rounds": total_rounds,
            "average_rounds_per_map": round(
                total_rounds / maps_played, 2
            ) if maps_played else 0
        })

    save_csv(
        "map_statistics.csv",
        map_rows,
        [
            "map",
            "maps_played",
            "total_rounds",
            "average_rounds_per_map"
        ]
    )

    # --------------------------------------------------
    # Build team map performance CSV
    # --------------------------------------------------

    team_rows = []

    for (team_name, map_name), record in sorted(team_map_stats.items()):

        maps_played = record["maps_played"]
        wins = record["wins"]

        team_rows.append({
            "team": team_name,
            "map": map_name,
            "maps_played": maps_played,
            "wins": wins,
            "losses": record["losses"],
            "win_rate": round(wins / maps_played * 100, 2)
            if maps_played else 0,
            "rounds_won": record["rounds_won"],
            "rounds_lost": record["rounds_lost"]
        })

    save_csv(
        "team_map_performance.csv",
        team_rows,
        [
            "team",
            "map",
            "maps_played",
            "wins",
            "losses",
            "win_rate",
            "rounds_won",
            "rounds_lost"
        ]
    )

    # --------------------------------------------------
    # Build player map performance CSV
    # --------------------------------------------------

    player_rows = []

    for (player_name, map_name), record in sorted(player_map_stats.items()):

        kills = record["kills"]
        deaths = record["deaths"]
        rounds_played = record["rounds_played"]

        player_rows.append({
            "player": player_name,
            "map": map_name,
            "kills": kills,
            "deaths": deaths,
            "kd_ratio": round(kills / deaths, 2) if deaths else "",
            "rounds_played": rounds_played,
            "kills_per_round": round(kills / rounds_played, 3)
            if rounds_played else 0
        })

    save_csv(
        "player_map_performance.csv",
        player_rows,
        [
            "player",
            "map",
            "kills",
            "deaths",
            "kd_ratio",
            "rounds_played",
            "kills_per_round"
        ]
    )

    # --------------------------------------------------
    # Final report
    # --------------------------------------------------

    print("\n-----------------------------------")
    print("MAP ANALYTICS COMPLETE")
    print("-----------------------------------")

    print(f"Matches available: {len(round_data)}")
    print(f"Maps processed: {processed_games}")
    print(f"Games missing original statistics: {missing_games}")
    print(f"Unique maps: {len(map_stats)}")
    print(f"Teams/map combinations: {len(team_map_stats)}")
    print(f"Players/map combinations: {len(player_map_stats)}")

    print("\nMap frequency:")

    for row in sorted(
        map_rows,
        key=lambda item: item["maps_played"],
        reverse=True
    ):
        print(
            f"  {row['map']}: {row['maps_played']} maps, "
            f"{row['total_rounds']} rounds"
        )


if __name__ == "__main__":
    main()
