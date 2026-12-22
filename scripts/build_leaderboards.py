
import json
import csv
import os
from collections import defaultdict

with open("data/champions_shanghai_stats.json", "r") as file:
    all_stats = json.load(file)

players = defaultdict(lambda: {
    "name": "",
    "team": "",
    "kills": 0,
    "deaths": 0,
    "matches": 0,
    "maps": 0
})

teams = defaultdict(lambda: {
    "name": "",
    "kills": 0,
    "deaths": 0,
    "wins": 0,
    "losses": 0,
    "matches": 0,
    "maps": 0
})

for match_id, match_data in all_stats.items():
    stats = match_data["statistics"]
    maps_played = len(stats.get("games") or [])

    for team in stats.get("teams") or []:
        team_id = str(team.get("id") or team["name"])
        team_data = teams[team_id]

        team_data["name"] = team["name"]
        team_data["kills"] += team.get("kills") or 0
        team_data["deaths"] += team.get("deaths") or 0
        team_data["matches"] += 1
        team_data["maps"] += maps_played

        if team.get("won"):
            team_data["wins"] += 1
        else:
            team_data["losses"] += 1

        for player in team.get("players") or []:
            player_id = str(player.get("id") or player["name"])
            player_data = players[player_id]

            player_data["name"] = player["name"]
            player_data["team"] = team["name"]
            player_data["kills"] += player.get("kills") or 0
            player_data["deaths"] += player.get("deaths") or 0
            player_data["matches"] += 1
            player_data["maps"] += maps_played


def calculate_kd(kills, deaths):
    return round(kills / deaths, 2) if deaths else 0


player_rows = []

for player in players.values():
    player_rows.append({
        **player,
        "kd": calculate_kd(player["kills"], player["deaths"]),
        "kills_per_map": round(
            player["kills"] / player["maps"], 2
        ) if player["maps"] else 0
    })

player_rows.sort(key=lambda x: x["kills"], reverse=True)

team_rows = []

for team in teams.values():
    team_rows.append({
        **team,
        "kd": calculate_kd(team["kills"], team["deaths"]),
        "kill_difference": team["kills"] - team["deaths"],
        "kills_per_map": round(
            team["kills"] / team["maps"], 2
        ) if team["maps"] else 0
    })

team_rows.sort(
    key=lambda x: (x["wins"], x["kd"]),
    reverse=True
)

os.makedirs("data", exist_ok=True)

with open("data/player_leaderboard.csv", "w", newline="") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=player_rows[0].keys()
    )
    writer.writeheader()
    writer.writerows(player_rows)

with open("data/team_leaderboard.csv", "w", newline="") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=team_rows[0].keys()
    )
    writer.writeheader()
    writer.writerows(team_rows)

print("\n========== TOP 20 PLAYERS BY KILLS ==========\n")

for rank, player in enumerate(player_rows[:20], start=1):
    print(
        f'{rank:>2}. {player["name"]:<15} '
        f'{player["team"]:<22} '
        f'Kills: {player["kills"]:<4} '
        f'Deaths: {player["deaths"]:<4} '
        f'K/D: {player["kd"]}'
    )

print("\n========== TEAM LEADERBOARD ==========\n")

for rank, team in enumerate(team_rows, start=1):
    print(
        f'{rank:>2}. {team["name"]:<22} '
        f'W-L: {team["wins"]}-{team["losses"]} '
        f'Kills: {team["kills"]:<5} '
        f'K/D: {team["kd"]}'
    )

print("\nSaved:")
print("data/player_leaderboard.csv")
print("data/team_leaderboard.csv")
