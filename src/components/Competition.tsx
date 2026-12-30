import { useQuery } from '@tanstack/react-query';
import { archiveSummary } from '@/lib/archive';

const fullDate = new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', year: 'numeric', month: 'short', day: 'numeric' });

export function formatDate(iso: string, start?: string) {
  const end = fullDate.format(new Date(iso));
  if (!start || iso === start) return end;
  return fullDate.formatRange(new Date(start), new Date(iso));
}

export function Competition({ result }: { result: { competition: string; source?: string } }) {
  if (!result.source) return <>{result.competition}</>;
  return (
    <a href={result.source} target="_blank" rel="noreferrer"
       className="underline decoration-text-muted underline-offset-4 hover:decoration-current"
       title="Open results source in a new tab">{result.competition}</a>
  );
}

export function Coverage() {
  const { data } = useQuery({ queryKey: ['coverage'], queryFn: archiveSummary, staleTime: Infinity });
  return (
    <details className="text-sm text-text-secondary leading-6">
      <summary className="cursor-pointer w-fit hover:text-text-primary">
        Selected results{data && ' through ' + formatDate(data.through)} · Sources
      </summary>
      <div className="max-w-3xl mt-2 space-y-2">
        <p>
          Scores count shared finals in this collection. Missing races, partial fields and changes of
          name or nationality can affect the totals. Date ranges show the meet dates when the exact
          final date is unavailable. Select a competition to open its source.
        </p>
        <p>
          {data && data.recentResults.toLocaleString('en-US') + ' results added since July 2023. '}
          Recent results include championships, Diamond League meets, major marathons and selected US races.
          The <a className="underline" href="https://github.com/thomascamminady/world-athletics-database">earlier archive</a> covers
          selected marks through July 1, 2023.
        </p>
        <p>
          Adapted from linked articles by Wikipedia contributors under{' '}
          <a className="underline" href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.
          {' '}<a className="underline" href="https://github.com/caseymanos/h2h/tree/main/data">Data, changes and credits</a>
        </p>
      </div>
    </details>
  );
}
