
import os
import requests
import json

# GRID API endpoint
url = "https://api-op.grid.gg/central-data/graphql"

# Retrieve API key from environment variable
api_key = os.getenv("GRID_API_KEY")

if not api_key:
    raise SystemExit("API key not found. Set GRID_API_KEY first.")

# GraphQL query: find tournament matches from December 10-22, 2026
query = """
query AllSeries {
    allSeries(
        filter: {
            startTimeScheduled: {
                gte: "2026-12-10T00:00:00Z"
                lte: "2026-12-22T23:59:59Z"
            }
        }
        orderBy: StartTimeScheduled
    ) {
        totalCount
        edges {
            node {
                id
                startTimeScheduled
                teams {
                    baseInfo {
                        id
                        name
                    }
                }
                tournament {
                    name
                    id
                }
            }
        }
        pageInfo {
            endCursor
            hasNextPage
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

print("HTTP Status:", response.status_code)

if response.status_code != 200:
    print("Request failed:", response.text[:1000])
    raise SystemExit()

result = response.json()

if "errors" in result:
    print("GraphQL errors:")
    print(json.dumps(result["errors"], indent=4))
    raise SystemExit()

series_data = result["data"]["allSeries"]

print("\nTotal series found:", series_data["totalCount"])
print("\nTOURNAMENT RESULTS\n")

for item in series_data["edges"]:
    match = item["node"]

    tournament = match.get("tournament", {})
    teams = match.get("teams", [])

    team_names = [
        team["baseInfo"]["name"]
        for team in teams
    ]

    print("Tournament:", tournament.get("name"))
    print("Series ID:", match["id"])
    print("Date:", match["startTimeScheduled"])
    print("Teams:", " vs ".join(team_names))
    print("-" * 50)
