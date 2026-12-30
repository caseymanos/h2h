"""Build H2H's static athlete index and lazy results shards using the standard library."""
import argparse
from collections import defaultdict
import csv
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import re
import unicodedata
from urllib.request import urlopen

SOURCE = "https://raw.githubusercontent.com/thomascamminady/world-athletics-database/9f0870f1fbf2bfc0792a1cccbb612df73809e4c0/data/data.csv"
SHA = "fc7762060fe7727141f7c5f73edbd4387a4edea5609e4a0e967f7e84cf29d4c2"
DATA = Path("data")
PEOPLE = DATA / "athletes.jsonl"
OUT = Path("public/archive")
SHARDS = 128
INDOOR = {"Hokie Invitational", "Doc Hale Invitational", "Millrose Games",
          "ASICS Sound Invite", "BU Terrier DMR Challenge"}
ALIASES = {("Sam Prakel", "USA", "male"): "Samuel Prakel"}


def compact(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def records(path):
    with path.open(encoding="utf-8") as file:
        for line in file:
            if line.strip():
                yield json.loads(line)


def checksum():
    digest = hashlib.sha256(SHA.encode())
    for file in [Path(__file__), PEOPLE, DATA / "finals.jsonl", DATA / "additions.jsonl"]:
        digest.update(file.read_bytes())
    return digest.hexdigest()


def historical(cache):
    if cache.exists():
        data = cache.read_bytes()
    else:
        with urlopen(SOURCE, timeout=90) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("Archive checksum mismatch")
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(data)
    return csv.DictReader(io.StringIO(data.decode()), delimiter=";")


def identity(name, country, sex):
    name = ALIASES.get((name, country, sex), name)
    name = unicodedata.normalize("NFKD", name.casefold())
    # Do not merge across countries or sexes, or by surname/initial alone.
    return "".join(c for c in name if c.isalnum()), country, sex


def recent_races():
    finals = list(records(DATA / "finals.jsonl"))
    for addition in records(DATA / "additions.jsonl"):
        # Replace a podium with a deeper field only when the meet, sex, event
        # and date interval agree. Never coalesce separate sections of a meet.
        matches = [r for r in finals if all(r[k] == addition[k] for k in ("meet", "sex", "event"))
                   and r.get("from", r["date"]) <= addition["date"] <= r["date"]]
        if matches:
            if len(matches) != 1 or not all(p in addition["results"] for p in matches[0]["results"]):
                raise ValueError(f"Review competing results for {addition['source']}")
            finals.remove(matches[0])
        finals.append(addition)
    return sorted(finals, key=lambda r: r["date"])


def build(cache, update):
    OUT.mkdir(parents=True, exist_ok=True)
    version = OUT / "version"
    if not update and version.exists() and version.read_text() == checksum() and all(
        (OUT / f"{key}.json").exists() for key in ["index", "summary", *range(SHARDS)]
    ):
        return

    legacy, races, index = {}, {}, []
    names = defaultdict(set)
    shards = [defaultdict(list) for _ in range(SHARDS)]
    for row in historical(cache):
        if not re.fullmatch(r"[1-9][0-9]*", row["Pos"]):
            continue
        name, dob, country, sex = (row[k] for k in ("Competitor", "DOB", "Nat", "Sex"))
        if not name or not row["Venue"] or not row["Date"]:
            continue
        # Retain the original archive order. Published athlete links depend on it.
        person = (name, dob, sex, country)
        if person not in legacy:
            athlete = legacy[person] = len(index) + 1
            index.append([name, country])
            if not dob or not dob[:4].isdigit() or int(dob[:4]) >= 1970:
                names[identity(name, country, sex)].add(athlete)
        athlete = legacy[person]
        race = (sex, row["Event"], row["Venue"], row["Date"])
        race_id = races.setdefault(race, len(races) + 1)
        shards[athlete % SHARDS][athlete].append([race_id, *race[1:], int(row["Pos"]), row["Mark"]])

    if len(index) != 32303:
        raise ValueError("The historical athlete IDs have changed")
    new_names, additions = {}, []
    for name, country, sex in records(PEOPLE):
        key = identity(name, country, sex)
        if key in new_names:
            raise ValueError(f"Duplicate athlete: {name}")
        new_names[key] = len(index) + 1
        index.append([name, country])

    finals = recent_races()
    counts = defaultdict(int)
    participants = set()
    for race_id, race in enumerate(finals, 1):
        day = race["date"]
        start = race.get("from", day)
        if not "2023-07-01" < start <= day or date.fromisoformat(start) > date.fromisoformat(day):
            raise ValueError(f"Invalid date range: {start} {day}")
        if not race["source"].startswith("https://") or race["sex"] not in {"male", "female"}:
            raise ValueError(f"Invalid metadata for {race['meet']}")
        meet = race["meet"]
        indoor = "Indoor" in meet or meet in INDOOR
        seen = set()
        for place, name, country, mark in race["results"]:
            if not isinstance(place, int) or place < 1 or not mark or not re.fullmatch("[A-Z]{3}", country):
                raise ValueError(f"Invalid result: {race['source']} {name}")
            key = identity(name, country, race["sex"])
            candidates = names.get(key, set())
            athlete = new_names.get(key)
            if not athlete and len(candidates) == 1:
                athlete = next(iter(candidates))
            if not athlete:
                if not update:
                    raise ValueError(f"Run npm run index:refresh to register {name}")
                athlete = new_names[key] = len(index) + 1
                index.append([name, country])
                additions.append([name, country, race["sex"]])
            if athlete in seen:
                raise ValueError(f"Duplicated athlete in {race['source']}: {name}")
            seen.add(athlete)
            participants.add(athlete)
            # Negative IDs identify individual results tables, including distinct
            # races at the same meet on the same date and at the same distance.
            shards[athlete % SHARDS][athlete].append([
                -race_id, race["event"], meet, day, place, mark,
                race["source"], race.get("from"), indoor
            ])
        if len(seen) < 2:
            raise ValueError(f"Insufficient results in {race['source']}")
        counts[day[:4]] += len(seen)

    if additions:
        with PEOPLE.open("a", encoding="utf-8") as file:
            file.writelines(compact(item) + "\n" for item in additions)
    summary = {"athletes": len(index), "through": finals[-1]["date"], "recentEvents": len(finals),
               "recentAthletes": len(participants), "recentResults": sum(counts.values()), "byYear": counts}
    version.unlink(missing_ok=True)
    for key, entries in [("index", index), ("summary", summary), *enumerate(shards)]:
        (OUT / f"{key}.json").write_text(compact(entries), encoding="utf-8")
    version.write_text(checksum())
    print(compact(summary))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("csv", nargs="?", type=Path, default=Path(".cache/legacy.csv"))
    cli.add_argument("--update", action="store_true", help="Append IDs for new athletes")
    args = cli.parse_args()
    build(args.csv, args.update)
