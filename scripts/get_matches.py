
import os
import requests
import json
import time

url = "https://api-op.grid.gg/central-data/graphql"
api_key = os.getenv("GRID_API_KEY")

headers = {
    "x-api-key": api_key,
    "Content-Type": "application/json"
}

query = """
query ChampionsMatches($after: String) {
    allSeries(
        first: 50
        after: $after
        filter: {
            tournament: {
                id: {
                    in: ["830901"]
                }
                includeChildren: {
                    equals: true
                }
            }
        }
    ) {
        totalCount
        pageInfo {
            endCursor
            hasNextPage
        }
        edges {
            node {
                id
                startTimeScheduled
                tournament {
                    id
                    name
                }
                teams {
                    baseInfo {
                        id
                        name
                    }
                }
            }
        }
    }
}
"""

after = None
all_matches = []

while True:
    response = requests.post(
        url,
        headers=headers,
        json={
            "query": query,
            "variables": {"after": after}
        },
        timeout=30
    )

    result = response.json()

    if "errors" in result:
        print(json.dumps(result["errors"], indent=4))
        break

    data = result["data"]["allSeries"]

    for edge in data["edges"]:
        all_matches.append(edge["node"])

    page_info = data["pageInfo"]

    print(f"Retrieved {len(all_matches)} / {data['totalCount']} matches")

    if not page_info["hasNextPage"]:
        break

    after = page_info["endCursor"]
    time.sleep(3.5)

if all_matches:
    os.makedirs("data", exist_ok=True)

    with open("data/champions_shanghai_matches.json", "w") as file:
        json.dump(all_matches, file, indent=4)

    print("\nMATCHES FOUND:", len(all_matches))
    print("\nMATCH LIST\n")

    for match in all_matches:
        teams = match.get("teams") or []
        team_names = [
            team["baseInfo"]["name"]
            for team in teams
            if team.get("baseInfo")
        ]

        print(
            f'ID: {match["id"]} | '
            f'{match["tournament"]["name"]} | '
            f'{" vs ".join(team_names)}'
        )

    print("\nSaved to data/champions_shanghai_matches.json")
