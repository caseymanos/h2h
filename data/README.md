# H2H results

This is a reviewed snapshot assembled on December 30, 2026. Coverage varies by athlete, event, country and year. There is no background refresh.

## Sources and reuse

- The [historical CSV](https://github.com/thomascamminady/world-athletics-database/tree/9f0870f1fbf2bfc0792a1cccbb612df73809e4c0) is published by Thomas Camminady under the [MIT license](../public/archive-LICENSE.txt). The original file stays outside this repository.
- The recent collection in `finals.jsonl` is adapted from articles by **English Wikipedia contributors** and shared under [Creative Commons Attribution-ShareAlike 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Each race's `source` points to the article revision and its history. The article list is in `pages.txt`. Changes include selecting individual finals, reading medal icons and ties, converting nation names into sports codes, standardizing events, dates, names and marks, and removing unsupported rows and notes. The same license applies to the Wikipedia-derived index entries and country lookup.
- `additions.jsonl` records selected individual performance facts from published results and reporting, with a source per race. It extends US coverage, particularly distance events. Only the listed finishers are included.
- The app links each modern result to its source. Earlier rows link to the historical archive. No endorsement is implied.

## How matching works

Each result lists place, athlete, country code and mark. The event identifies the competition, sex, discipline, date and source. A separate `from` field marks the start of a multi-day meet if only the range is available. A results table gets its own race ID, so runners in different races at the same meet cannot be matched by date alone. A more complete result can replace a podium when the places agree.

The legacy archive uses numeric finishing places grouped by sex, event, venue and date. Its old athlete IDs remain unchanged. For new rows the builder compares normalized full name, country code and sex. A link to a legacy entry requires a unique candidate and either a missing birth date or a birth year of 1970 or later. Distinct athletes can share names, and a name change or new national team can split an athlete. The new ID list in `athletes.jsonl` is append-only. Keep its line order intact to preserve shared links.

## Updating the snapshot

From the repository root, use a Python virtual environment for the one-time import dependency.

~~~sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r scripts/requirements-refresh.txt
python -m unittest discover -s tests
~~~

To add a new supported English Wikipedia meet or individual final, pass one or more article titles. Replace the sample title with the real article. Only new pages are fetched.

~~~sh
npm run results:import -- "YEAR Meet name"
npm run index:refresh
npm test
npm run build
~~~

For a full import, run `npm run results:import` without titles. The importer reuses HTML in `.cache/wiki` and waits between new requests. To revisit a changed article, remove just its cached file before a full import. Source tables change over time. Check the diff and `.cache/wiki/no-results.txt` for omissions. Verify the event, date, finalists, country codes, same-day races and podiums before publishing. Avoid guessing when rounds or places are ambiguous.

For a manually checked race, add a line to `additions.jsonl` using the surrounding format. Include a source, then run the same index, test and build commands. Refresh the snapshot counts in the root README from `public/archive/summary.json` and publish through the H2H project. The build uses the checked-in data, so normal development and deployment only need Python's standard library.
