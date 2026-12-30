"""Build a compact search index and lazy result shards from the MIT-licensed archive."""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.request import urlopen
from collections import defaultdict

SOURCE = "https://raw.githubusercontent.com/thomascamminady/world-athletics-database/9f0870f1fbf2bfc0792a1cccbb612df73809e4c0/data/data.csv"
SHA = "fc7762060fe7727141f7c5f73edbd4387a4edea5609e4a0e967f7e84cf29d4c2"
out = Path("public/archive")
out.mkdir(parents=True, exist_ok=True)
if (out / "version").exists() and (out / "version").read_text() == SHA:
    sys.exit()
data = Path(sys.argv[1]).read_bytes() if len(sys.argv)>1 else urlopen(SOURCE, timeout=60).read()
if hashlib.sha256(data).hexdigest() != SHA:
    raise ValueError("Archive checksum mismatch")
people, races, index = {}, {}, []
shards = [defaultdict(list) for _ in range(128)]
for row in csv.DictReader(data.decode().splitlines(), delimiter=";"):
    # Bare places only. Exclude heats, qualifying rounds and split finals.
    if not re.fullmatch(r"[1-9][0-9]*", row["Pos"]):
        continue
    name, dob, country = row["Competitor"], row["DOB"], row["Nat"]
    if not name or not row["Venue"] or not row["Date"]:
        continue
    identity = (name, dob, row["Sex"], country)
    if identity not in people:
        people[identity] = len(index)+1
        index.append([name, country])
    athlete = people[identity]
    race = (row["Sex"], row["Event"], row["Venue"], row["Date"])
    race_id = races.setdefault(race, len(races)+1)
    shards[athlete % len(shards)][athlete].append(
        [race_id, *race[1:], int(row["Pos"]), row["Mark"]])
for key, entries in [("index", index), *enumerate(shards)]:
    (out / f"{key}.json").write_text(json.dumps(entries, separators=(",",":")))
print(len(index), "athletes,", len(races), "events")
(out / "version").write_text(SHA)
