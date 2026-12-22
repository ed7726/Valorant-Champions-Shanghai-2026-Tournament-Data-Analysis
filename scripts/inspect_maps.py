
import json

with open("data/champions_shanghai_stats.json", "r") as file:
    data = json.load(file)

# Inspect the first match
first_match_id = next(iter(data))
match = data[first_match_id]

print("MATCH ID:", first_match_id)

stats = match["statistics"]

print("\nSERIES-LEVEL FIELDS:")
print(list(stats.keys()))

print("\nNUMBER OF GAMES:", len(stats["games"]))

for game in stats["games"]:
    print("\n-----------------------------")
    print("GAME:", game["sequenceNumber"])
    print("AVAILABLE GAME FIELDS:")
    print(list(game.keys()))

    print("\nGAME DATA:")
    print(json.dumps(game, indent=4))

    break
