
import os
import requests
import json

url = "https://api-op.grid.gg/central-data/graphql"
api_key = os.getenv("GRID_API_KEY")

headers = {
    "x-api-key": api_key,
    "Content-Type": "application/json"
}

query = """
query ValorantTournaments {
    tournaments(
        filter: {
            title: {
                id: {
                    in: ["6"]
                }
            }
        }
    ) {
        totalCount
        edges {
            node {
                id
                name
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
    print(json.dumps(result["errors"], indent=4))
else:
    tournaments = result["data"]["tournaments"]

    print("\nTOTAL VALORANT TOURNAMENTS:", tournaments["totalCount"])
    print("\nTOURNAMENT LIST\n")

    for edge in tournaments["edges"]:
        tournament = edge["node"]
        print(f'{tournament["name"]} | ID: {tournament["id"]}')
