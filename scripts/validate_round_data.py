
import csv
import json
from pathlib import Path
from collections import defaultdict


STATS_FILE = Path("data/champions_shanghai_stats.json")
ROUND_FILE = Path("data/champions_shanghai_round_details.json")

TEAM_OUTPUT = Path("data/validation_team_totals.csv")
PLAYER_OUTPUT = Path("data/validation_player_totals.csv")


def number(value):
    try:
        return int(value or 0)
    except (ValueError, TypeError):
        return 0


def save_csv(path, rows, columns):
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Created: {path} ({len(rows)} rows)")


def main():

    with open(STATS_FILE, encoding="utf-8") as file:
        stats = json.load(file)

    with open(ROUND_FILE, encoding="utf-8") as file:
        round_data = json.load(file)

    team_rows = []
    player_rows = []

    team_matches = 0
    team_mismatches = 0
    player_matches = 0
    player_mismatches = 0
    missing_records = 0

    for match_id, match in round_data.items():

        original = stats.get(match_id)

        if not original:
            print(f"Missing original match: {match_id}")
            missing_records += 1
            continue

        original_games = {
            game.get("sequenceNumber"): game
            for game in original.get("statistics", {}).get("games", [])
        }

        for game in match.get("games", []):

            game_number = game.get("sequenceNumber")
            original_game = original_games.get(game_number)

            if not original_game:
                print(f"Missing original game: {match_id}, game {game_number}")
                missing_records += 1
                continue

            # Aggregate all round-level team/player statistics.
            team_totals = defaultdict(lambda: {
                "kills": 0,
                "deaths": 0,
                "players": defaultdict(lambda: {
                    "kills": 0,
                    "deaths": 0
                })
            })

            segments = game.get("segments") or []

            for segment in segments:
                for team in segment.get("teams") or []:

                    team_name = team.get("name", "Unknown")
                    record = team_totals[team_name]

                    record["kills"] += number(team.get("kills"))
                    record["deaths"] += number(team.get("deaths"))

                    for player in team.get("players") or []:

                        name = player.get("name", "Unknown")
                        player_record = record["players"][name]

                        player_record["kills"] += number(
                            player.get("kills")
                        )
                        player_record["deaths"] += number(
                            player.get("deaths")
                        )

            # Compare team totals.
            for original_team in original_game.get("teams", []):

                team_name = original_team.get("name", "Unknown")
                round_team = team_totals.get(team_name)

                if round_team is None:
                    missing_records += 1
                    continue

                original_kills = number(original_team.get("kills"))
                original_deaths = number(original_team.get("deaths"))

                round_kills = round_team["kills"]
                round_deaths = round_team["deaths"]

                kills_match = original_kills == round_kills
                deaths_match = original_deaths == round_deaths

                status = "MATCH" if kills_match and deaths_match else "MISMATCH"

                if status == "MATCH":
                    team_matches += 1
                else:
                    team_mismatches += 1

                team_rows.append({
                    "match_id": match_id,
                    "game": game_number,
                    "team": team_name,
                    "original_kills": original_kills,
                    "round_kills": round_kills,
                    "kills_difference": round_kills - original_kills,
                    "original_deaths": original_deaths,
                    "round_deaths": round_deaths,
                    "deaths_difference": round_deaths - original_deaths,
                    "status": status
                })

                # Compare player totals for this team.
                original_players = original_team.get("players", [])

                for original_player in original_players:

                    player_name = original_player.get("name", "Unknown")

                    round_player = round_team["players"].get(player_name)

                    if round_player is None:
                        player_mismatches += 1

                        player_rows.append({
                            "match_id": match_id,
                            "game": game_number,
                            "team": team_name,
                            "player": player_name,
                            "original_kills": number(original_player.get("kills")),
                            "round_kills": "",
                            "kills_difference": "",
                            "original_deaths": number(original_player.get("deaths")),
                            "round_deaths": "",
                            "deaths_difference": "",
                            "status": "MISSING"
                        })
                        continue

                    original_kills = number(original_player.get("kills"))
                    original_deaths = number(original_player.get("deaths"))

                    round_kills = round_player["kills"]
                    round_deaths = round_player["deaths"]

                    kills_match = original_kills == round_kills
                    deaths_match = original_deaths == round_deaths

                    status = (
                        "MATCH"
                        if kills_match and deaths_match
                        else "MISMATCH"
                    )

                    if status == "MATCH":
                        player_matches += 1
                    else:
                        player_mismatches += 1

                    player_rows.append({
                        "match_id": match_id,
                        "game": game_number,
                        "team": team_name,
                        "player": player_name,
                        "original_kills": original_kills,
                        "round_kills": round_kills,
                        "kills_difference": round_kills - original_kills,
                        "original_deaths": original_deaths,
                        "round_deaths": round_deaths,
                        "deaths_difference": round_deaths - original_deaths,
                        "status": status
                    })

    # Save detailed reports.
    save_csv(
        TEAM_OUTPUT,
        team_rows,
        [
            "match_id", "game", "team",
            "original_kills", "round_kills", "kills_difference",
            "original_deaths", "round_deaths", "deaths_difference",
            "status"
        ]
    )

    save_csv(
        PLAYER_OUTPUT,
        player_rows,
        [
            "match_id", "game", "team", "player",
            "original_kills", "round_kills", "kills_difference",
            "original_deaths", "round_deaths", "deaths_difference",
            "status"
        ]
    )

    print("\n-----------------------------------")
    print("DATA VALIDATION RESULTS")
    print("-----------------------------------")

    print(f"Team records matched: {team_matches}")
    print(f"Team records mismatched: {team_mismatches}")

    print(f"Player records matched: {player_matches}")
    print(f"Player records mismatched/missing: {player_mismatches}")

    print(f"Missing match/game/team records: {missing_records}")

    if team_mismatches == 0 and player_mismatches == 0 and missing_records == 0:
        print("\nAll checked totals match!")
    else:
        print("\nDifferences found. Review the validation CSV files.")

    print("\nValidation files:")
    print(TEAM_OUTPUT)
    print(PLAYER_OUTPUT)


if __name__ == "__main__":
    main()
