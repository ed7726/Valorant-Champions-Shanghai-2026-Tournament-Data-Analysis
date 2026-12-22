
import os
import requests
import json

url = "https://api-op.grid.gg/live-data-feed/series-state/graphql"
api_key = os.getenv("GRID_API_KEY")

headers = {
    "x-api-key": api_key,
    "Content-Type": "application/json"
}

query = """
query MatchStats {
    seriesState(id: "3006356") {
        started
        finished
        startedAt
        teams {
            id
            name
            won
            score
            kills
            deaths
            players {
                id
                name
                kills
                deaths
            }
        }
        games {
            sequenceNumber
            teams {
                id
                name
                won
                score
                kills
                deaths
                players {
                    id
                    name
                    kills
                    deaths
                }
            }
        }
    }
}
"""

response = requests.post(
    url,
    headers=headers,
    json={"query": query},
    timeout=30
)

print("Status:", response.status_code)

result = response.json()

if "errors" in result:
    print("\nAPI ERRORS:")
    print(json.dumps(result["errors"], indent=4))
else:
    stats = result["data"]["seriesState"]

    os.makedirs("data", exist_ok=True)

    with open("data/test_match_stats.json", "w") as file:
        json.dump(stats, file, indent=4)

    print("\nMATCH STATUS")
    print("Started:", stats["started"])
    print("Finished:", stats["finished"])

    print("\nTEAM AND PLAYER STATISTICS")

    for team in stats["teams"]:
        print(f'\n{team["name"]}')
        print("Won:", team["won"])
        print("Score:", team["score"])
        print("Kills:", team["kills"])
        print("Deaths:", team["deaths"])

        for player in team["players"]:
            print(
                f'  {player["name"]}: '
                f'{player["kills"]} kills, '
                f'{player["deaths"]} deaths'
            )

    print("\nMaps/Games:", len(stats["games"]))
    print("Saved to data/test_match_stats.json")
