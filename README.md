# H2H Athletics

[Compare athletes](https://caseymanos.com/h2h/) in shared track, field and road finals. Try [Hocker and Teare in 2026](https://caseymanos.com/h2h/#a=106&b=138&year=2026), [Kipyegon and Hull](https://caseymanos.com/h2h/#a=18150&b=18164) or [Warholm and Benjamin](https://caseymanos.com/h2h/#a=3744&b=3745).

Select one athlete for individual results. Add another for the head-to-head record. Filter by year or event, share the URL, or select a meet to check the source.

## Coverage

The December 2026 snapshot includes 37,323 searchable entries and selected performances through December 13. The original archive ends on July 1, 2023. The extension adds 20,408 finishes across 1,956 events, including 7,052 finishes in 2026.

A score counts wins in the available results. Some competitions have only podium places, some athletes have changed names, and many meets are absent. A missing race says nothing about whether the athletes competed. Dates shown as ranges refer to a meet window. See [sources, inclusion rules and refresh instructions](data/README.md).

## Development

Use Node 22.18+ and Python 3.10+. No account or API key is needed.

~~~sh
npm ci
npm run dev
npm test
npm run build
~~~

The first build downloads a checksum-verified CSV. For offline use, put a copy in `.cache/legacy.csv`. Python builds a name index and 128 result shards. Search and matching run in the browser. The public site uses only static files and fetches results for selected athletes on demand.

Serve `dist` at `/h2h/`. The personal site forwards that path to the H2H deployment. The older experimental Convex integration is opt-in and depends on an unavailable third-party proxy. Its athlete IDs belong to a separate system.

## Credits

Historical results © Thomas Camminady, 2023, [MIT license](public/archive-LICENSE.txt). Recent results include adaptations from English Wikipedia contributors, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The [data directory](data/) gives each race its source and describes the changes.
