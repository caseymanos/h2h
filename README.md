# H2H Athletics

[Compare athletes](https://caseymanos.com/h2h/) · Try Cole Hocker and Cooper Teare, then filter to One Mile.

Search 32,303 athlete entries and compare finishing places in shared events. Search and matching run in the browser. Only the name index and the selected athletes’ result shards are fetched.

## What the score means

The score counts wins in the available data. The [World Athletics archive](https://github.com/thomascamminady/world-athletics-database) contains selected performances through July 1, 2023. Coverage is incomplete and favors fast marks. An absent matchup does not mean two athletes never raced.

The importer keeps numeric finishing places and drops heat and split-final suffixes. It groups by sex, event, venue and date. Different meets on the same date stay separate. Rounds without a suffix can be ambiguous. Changes of name or nationality can split one athlete into multiple entries.

## Run locally

Use Node 22.18+ and Python 3.10+. Run `npm ci`, then `npm run dev` and open the printed URL under `/h2h/`. The first run downloads a checksum-verified CSV. To build offline, run `python3 scripts/archive.py path/to/data.csv` first.

Run `npm test` for matching checks and `npm run build` for the production bundle. Serve the contents of dist under /h2h/. The public site proxies that prefix to Vercel.

The original Convex integration is optional. Leave VITE_CONVEX_URL unset to match production. The external athlete search service returned HTTP 500 during recovery.

Data © Thomas Camminady, 2023. See [MIT license](public/archive-LICENSE.txt).
