
import os
import json
import time
import requests

url = "https://api-op.grid.gg/live-data-feed/series-state/graphql"
api_key = os.getenv("GRID_API_KEY")

headers = {
    "x-api-key": api_key,
    "Content-Type": "application/json"
}

query = """
query MatchStats($id: ID!) {
    seriesState(id: $id) {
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

with open("data/champions_shanghai_matches.json", "r") as file:
    matches = json.load(file)

all_stats = {}
failed = []

for index, match in enumerate(matches, start=1):
    match_id = str(match["id"])

    print(f"\n[{index}/{len(matches)}] Retrieving match {match_id}...")

    success = False

    while not success:
        try:
            response = requests.post(
                url,
                headers=headers,
                json={
                    "query": query,
                    "variables": {"id": match_id}
                },
                timeout=30
            )

            result = response.json()

            if response.status_code == 429 or "rate limit" in json.dumps(
                result.get("errors", [])
            ).lower():
                print("Rate limit reached. Waiting 65 seconds...")
                time.sleep(65)
                continue

            if "errors" in result:
                print("API error:", result["errors"])
                failed.append(match_id)
                break

            stats = result["data"]["seriesState"]

            if stats is None:
                print("No statistics available.")
                failed.append(match_id)
                break

            all_stats[match_id] = {
                "match_info": match,
                "statistics": stats
            }

            print(
                f'  Finished: {stats["finished"]} | '
                f'Games: {len(stats["games"] or [])}'
            )

            for team in stats["teams"]:
                print(
                    f'  {team["name"]}: '
                    f'{team["kills"]} kills, '
                    f'{team["deaths"]} deaths, '
                    f'Score {team["score"]}'
                )

            success = True

        except requests.RequestException as error:
            print("Connection error:", error)
            print("Retrying in 10 seconds...")
            time.sleep(10)

    time.sleep(3.5)

os.makedirs("data", exist_ok=True)

with open("data/champions_shanghai_stats.json", "w") as file:
    json.dump(all_stats, file, indent=4)

print("\n========== COLLECTION COMPLETE ==========")
print("Matches retrieved:", len(all_stats))
print("Matches failed:", len(failed))

if failed:
    print("Failed match IDs:", failed)

print("\nSaved to data/champions_shanghai_stats.json")
