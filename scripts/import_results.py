"""Import selected English Wikipedia athletics finals into a reviewed snapshot.

Run from the repository root. Only the refresh step needs lxml or network access
to Wikipedia. Normal Vite builds read data/finals.jsonl. See data/README.md.
"""
import argparse
import calendar
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re
import time
from urllib.parse import quote
from urllib.request import Request, urlopen

from lxml import html

DATA = Path("data")
COUNTRIES = json.loads((DATA / "countries.json").read_text())
AGENT = "H2H-Athletics/1.0 (https://caseymanos.com/h2h/; https://github.com/caseymanos/h2h)"
MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if i}
MONTH = "(" + "|".join(MONTHS) + ")"
SKIPPED = Counter()


def text(element):
    return " ".join(" ".join(element.itertext()).split()) if element is not None else ""


def read_page(title, cache, fetch):
    path = cache / (title.replace("/", "~") + ".html")
    if not path.exists():
        if not fetch:
            raise FileNotFoundError(f"Missing {title}. Use --fetch to download uncached articles.")
        time.sleep(1)
        url = "https://en.wikipedia.org/wiki/" + quote(title, safe="()_',:-")
        with urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=30) as response:
            body = response.read()
        if b"oldid=" not in body:
            raise ValueError(f"Missing article revision for {title}")
        path.write_bytes(body)
    raw = path.read_text()
    page = html.fromstring(raw)
    for element in page.xpath('//sup|//style|//span[@class="sortkey"]|//span[@class="mw-editsection"]'):
        element.drop_tree()
    revision = re.findall(r"[?&;]oldid=(\d+)", raw)
    if not revision:
        raise ValueError(f"No source link for {title}")
    return page, "https://en.wikipedia.org/w/index.php?oldid=" + revision[-1]


def dates(label, year):
    """Accept day-first and US date order. Preserve multi-day meet ranges."""
    label = label.lower().replace("–", "-").replace("—", "-")
    label = re.sub(r"\b(?:and|&)\b", "-", label)
    label = re.sub(r"\s*-\s*", "-", label)
    found = []
    for part in re.finditer(r"\b(\d{1,2})(?:-(\d{1,2}))?\s+" + MONTH + r"\b", label):
        for day in part.group(1, 2):
            if day:
                found.append(date(year, MONTHS[part[3]], int(day)))
    if not found:
        for part in re.finditer(MONTH + r"\s+(\d{1,2})(?:-(\d{1,2}))?\b", label):
            for day in part.group(2, 3):
                if day:
                    found.append(date(year, MONTHS[part[1]], int(day)))
    if not found or (max(found) - min(found)).days > 20:
        raise ValueError(f"Ambiguous date {label} in {year}")
    return min(found).isoformat(), max(found).isoformat()


def discipline(raw):
    name = raw.lower().replace("_", " ").replace(",", "").strip()
    name = re.sub(r"^(?:wo)?men(?:'s)?\s+", "", name)
    name = re.sub(r"\s*\([^)]*\)\s*$", "", name).strip()
    name = re.sub(r"\s+[-+−][\d.]+.*$", "", name)
    if name in {"mile", "1 mile", "one mile", "bowerman mile"}:
        return "One Mile"
    if name in {"2 miles", "two miles", "2 mile"}:
        return "Two Miles"
    if name in {"5 km", "5 kilometres", "5 kilometers", "5km"}:
        return "5 Kilometres"
    if name in {"pole vault", "high jump", "long jump", "triple jump", "javelin throw",
                "hammer throw", "discus throw", "shot put", "marathon", "half marathon",
                "heptathlon", "pentathlon", "decathlon", "road mile"}:
        return name.title()
    match = re.fullmatch(r"(\d{2,5})\s*m(?:etre|eter)?s?(?:\s+(hurdles|steeplechase))?", name)
    if match:
        return f"{match[1]} Metres" + (" " + match[2].title() if match[2] else "")
    return None


def event_for(title, heading, caption):
    """Use an explicit final or a single ranked table. Never infer gender by table order."""
    if "_–_" in title:
        label = title.split("_–_")[-1].replace("_", " ")
        if heading.lower() not in {"final", "results", "overall results", "final results",
                                   "final standings", "final ranking", "finals", "overall"}:
            return None
        if re.search(r"\([TF]\d+\)", label):
            return None
        raw = label
    else:
        label = f"{heading} {caption}".lower()
        if re.search(r"wheelchair|handcycle|team|relay|u18|mixed|heat|semi-final|qualifying", label):
            return None
        if title.endswith("_Marathon"):
            raw = "Marathon"
        elif "Cross_Country" in title:
            if "senior" not in label:
                return None
            return ("male" if re.search(r"\bmen\b", label) else "female", "Cross Country")
        elif "NCAA_" in title or "Road_Running" in title:
            raw = "Road Mile" if "Road_Running" in title and heading.lower().endswith("mile") else heading
        else:
            raw = caption
    sex = re.search(r"\b(wo)?men\b", label, re.I)
    event = discipline(raw)
    if sex and event:
        return ("female" if sex[1] else "male", event)


def rank(cell):
    value = text(cell).strip(" =.")
    if value.isdigit() and 0 < int(value) <= 10000:
        return int(value)
    # Podiums are sometimes icons without any text.
    for alt in cell.xpath(".//img/@alt"):
        match = re.match(r"([123])(?:st|nd|rd) place", alt)
        if match:
            return int(match[1])
        for place, token in enumerate(["gold", "silver", "bronze"], 1):
            if token in alt.lower():
                return place


def rows(table):
    """Expand row and column spans, including shared rank cells in ties."""
    remaining = {}
    for tr in table.xpath("./tr|./thead/tr|./tbody/tr"):
        out = {key: val for key, (val, _) in remaining.items()}
        remaining = {k: (v, n-1) for k, (v, n) in remaining.items() if n > 1}
        pos = 0
        for cell in tr.xpath("./td|./th"):
            while pos in out:
                pos += 1
            for _ in range(int(cell.get("colspan", 1))):
                out[pos] = cell
                span = int(cell.get("rowspan", 1))
                if span > 1:
                    remaining[pos] = (cell, span-1)
                pos += 1
        if out:
            yield [out.get(i) for i in range(max(out)+1)]


def clean_name(raw):
    raw = re.sub(r"\s*\(\s*[A-Z]{3}\s*\)\s*$", "", raw)
    raw = re.sub(r"\s*\[\s*[a-z]{2,3}\s*\]", "", raw)
    raw = raw.replace(" ’", "’").replace(" - ", "-").replace(chr(96), "'").strip(" *≠")
    if any(ch in raw for ch in "0123456789|:()[]") or not raw or len(raw) > 75:
        return None
    return raw


def read_results(table):
    grid = rows(table)
    headers = next(grid, [])
    header = [text(c).lower().split(" (")[0] for c in headers]
    if not header or header[0] not in {"place", "rank", "position", "pos.", "pos"}:
        return []
    def column(*names):
        return next((i for i, v in enumerate(header) if v in names), None)
    who = column("athlete", "name", "competitor")
    nation = column("nation", "nationality", "country", "team/nation", "noc")
    score = column("time", "result", "results", "mark", "height", "distance", "points", "points total",
                   "total points", "overall points", "performance", "best jump", "best throw")
    if who is None or score is None or "heat" in header or "group" in header:
        return []
    # A multi-column Distance header covers the attempts and the final mark.
    while score + 1 < len(headers) and headers[score+1] is headers[score]:
        score += 1
    results = []
    for cells in grid:
        if len(cells) <= max(who, nation or 0, score) or cells[0] is None:
            continue
        place = rank(cells[0])
        if not place:
            continue
        athlete = text(cells[who])
        if nation is None:
            national = re.match(r"^(.+?)\s*\(\s*(.+?)\s*\)$", athlete)
            if not national:
                continue
            athlete, raw = national.groups()
        else:
            raw = re.sub(r"\s*\(\s*[A-Z]{3}\s*\)$", "", text(cells[nation]))
        country = raw if re.fullmatch("[A-Z]{3}", raw) else COUNTRIES.get(raw)
        if not country:
            SKIPPED["nation " + raw] += 1
            continue
        name = clean_name(athlete)
        mark = re.match(r"^(\d{1,5}(?::\d{2}){0,2}(?:\.\d{1,3})?)(?:$|\s|m\b|\()", text(cells[score]))
        if name and mark and mark[1].strip("0."):
            value = mark[1]
            if re.fullmatch(r"[1-9]\d:\d\d:\d\d", value):
                # Track times are minutes, seconds and hundredths.
                value = value[:-3] + "." + value[-2:]
            results.append([place, name, country, value])
        else:
            SKIPPED["unreadable name/mark"] += 1
    return results


def usa_podium(table, heading, meet, first, last, link):
    """National summary tables give at most three places. Skip merged cells/ties."""
    if not re.search(r"\b(?:track|field)\b", heading, re.I):
        return
    parent = text(next(iter(table.xpath("preceding::h2[1]")), None))
    group = re.search(r"\b(wo)?men\b", heading+" "+parent, re.I)
    if not group:
        return
    sex = "female" if group[1] else "male"
    trs = table.xpath("./tr|./tbody/tr")
    if not trs or text(trs[0]) != "Event Gold Silver Bronze":
        return
    for tr in trs[1:]:
        cells = tr.xpath("./td|./th")
        if len(cells) != 7 or tr.xpath(".//td[@colspan]|.//td[@rowspan]"):
            continue
        event = discipline(text(cells[0]).split(" (")[0])
        if not event or event in {"Marathon", "Half Marathon", "Decathlon", "Heptathlon", "Pentathlon"}:
            continue
        places = []
        for i in range(3):
            name = clean_name(text(cells[1+i*2]))
            mark = re.match(r"^(\d+(?::\d{2})?(?:\.\d+)?)(?:$|\s)", text(cells[2+i*2]))
            if name and mark:
                places.append([i+1, name, "USA", mark[1]])
        if len(places) == 3:
            yield {"date": last, "from": first, "meet": meet, "sex": sex, "source": link,
                   "event": event, "results": places}


def parse(title, cache, fetch=False):
    page, link = read_page(title, cache, fetch)
    year = int(re.search(r"\b20\d\d\b", title.replace("_", " "))[0])
    info = [text(tr) for tr in page.xpath('//table[contains(@class, "infobox")]//tr')]
    label = next((v for v in info if re.match(r"^Dates? ", v)), None)
    if not label:
        raise ValueError(f"No date for {title}")
    if "USA_Indoor" in title:
        # Combined events ran on separate weekends. They are excluded here.
        label = {2024: "February 16-17", 2026: "February 28-March 1"}.get(year, label)
    first, last = dates(label, year)
    if last <= "2023-07-01":
        return []
    meet = title.split("_–_")[0].replace("Athletics_at_the_", "").replace("_", " ")
    meet = re.sub(r"^20\d\d ", "", meet)
    meet = meet.replace("NCAA Division I Outdoor Track and Field Championships", "NCAA Division I Outdoor Championships")
    if "United_States_Olympic_trials" in title:
        meet = "U.S. Olympic Trials"
    if "_–_" in title and re.search(r"\(final\)|\(finals\)|& final|& finals", label, re.I):
        # Championship event articles list dates in order, ending with the final.
        first = last
    races = []
    for table in page.xpath('//table[contains(@class,"wikitable")]'):
        heading = text(next(iter(table.xpath('preceding::*[self::h2 or self::h3 or self::h4 or self::h5][1]')), None))
        if "USA_" in title or "United_States_Olympic_trials" in title:
            races.extend(usa_podium(table, heading, meet, first, last, link))
            continue
        event = event_for(title, heading, text(table.find("caption")))
        if not event:
            continue
        sex, discipline_name = event
        places = read_results(table)
        if len(places) < 2 or min(r[0] for r in places) != 1:
            continue
        if len(set((p[1], p[2]) for p in places)) != len(places):
            SKIPPED["ambiguous standings " + title] += 1
            continue
        race = dict(date=last, meet=meet, event=discipline_name, sex=sex, source=link, results=places)
        if first != last:
            race["from"] = first
        races.append(race)
    return races


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("titles", nargs="*", help="Append new articles by English Wikipedia title")
    parser.add_argument("--cache", type=Path, default=Path(".cache/wiki"))
    parser.add_argument("--fetch", action="store_true", help="Fetch missing pages listed in data/pages.txt")
    parser.add_argument("--out", type=Path, default=DATA / "finals.jsonl")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    pages = DATA / "pages.txt"
    existing = pages.read_text().splitlines()
    articles = sorted(set(t.strip().replace(" ", "_") for t in args.titles)) if args.titles else existing
    races, empty = [], []
    if args.titles:
        if args.out != DATA / "finals.jsonl":
            parser.error("Use the default output when appending articles")
        if any(t in existing or not re.fullmatch(r"[\w,().’'–-]+", t) for t in articles):
            parser.error("Supply only new article titles. To refresh existing articles use a full import.")
        races = [json.loads(line) for line in args.out.read_text().splitlines()]
    for title in articles:
        try:
            rows_for_page = parse(title, args.cache, args.fetch)
        except ValueError as e:
            raise ValueError(f"{title}: {e}") from e
        if not rows_for_page:
            empty.append(title)
        races.extend(rows_for_page)
    races.sort(key=lambda r: (r["date"], r["meet"], r["sex"], r["event"]))
    print("Top skipped items:", SKIPPED.most_common(18))
    print(f"{len(articles)} pages, {len(empty)} without a qualifying table, "
          f"{len(races)} finals, {sum(len(r['results']) for r in races)} places")
    (args.cache / "no-results.txt").write_text("\n".join(empty) + "\n")
    if not races or (args.titles and empty):
        raise ValueError("No supported results for one or more pages. See no-results.txt in the cache.")
    args.out.write_text("".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in races))
    if args.titles:
        pages.write_text("\n".join(sorted(existing + articles)) + "\n")


if __name__ == "__main__":
    main()
