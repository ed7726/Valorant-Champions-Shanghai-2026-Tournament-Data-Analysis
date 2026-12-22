
import os
import requests

api_key = os.getenv("GRID_API_KEY")

if not api_key:
    raise ValueError("GRID_API_KEY is not set.")

url = "https://api-op.grid.gg/live-data-feed/series-state/graphql"

query = """
query MatchDetails {
    seriesState(id: "3006356") {
        games {
            sequenceNumber
            map {
                name
            }
            segments {
                sequenceNumber
                teams {
                    name
                    kills
                    deaths
                    players {
                        name
                        kills
                        deaths
                    }
                }
            }
        }
    }
}
"""

headers = {
    "x-api-key": api_key,
    "Content-Type": "application/json"
}

response = requests.post(
    url,
    headers=headers,
    json={"query": query},
    timeout=30
)

print("HTTP STATUS:", response.status_code)

result = response.json()

if "errors" in result:
    print("GRAPHQL ERRORS:")
    for error in result["errors"]:
        print(error["message"])
    raise SystemExit

games = result["data"]["seriesState"]["games"]

for game in games:
    print("\n" + "=" * 45)
    print("GAME:", game["sequenceNumber"])
    print("MAP:", game.get("map"))

    segments = game.get("segments") or []
    print("TOTAL SEGMENTS:", len(segments))

    for segment in segments:
        print(f"\nROUND {segment['sequenceNumber']}")

        for team in segment["teams"]:
            print(
                f"  {team['name']}: "
                f"{team['kills']} kills, "
                f"{team['deaths']} deaths"
            )

            for player in team.get("players", []):
                if player["kills"] > 0:
                    print(
                        f"    {player['name']}: "
                        f"{player['kills']} kills"
                    )

