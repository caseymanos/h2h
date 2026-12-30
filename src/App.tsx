import { useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Loader2 } from 'lucide-react';
import { archiveAthlete, archiveMode } from '@/lib/archive';
import { readSelection, selectionHash, type Selection } from '@/lib/share';
import { filterResults } from '@/lib/matching';
import { AthleteSearch } from '@/components/AthleteSearch';
import { RecordSummary } from '@/components/RecordSummary';
import { Coverage } from '@/components/Competition';
import { DisciplineFilter } from '@/components/DisciplineFilter';
import { MatchupTable } from '@/components/MatchupTable';
import { MissingRaceButton } from '@/components/MissingRaceButton';
import { EmptyState } from '@/components/EmptyState';
import { AthleteResultsTable } from '@/components/AthleteResultsTable';
import { useAthleteResults } from '@/hooks/useAthleteResults';
import { useHeadToHead } from '@/hooks/useHeadToHead';
import type { SelectedAthlete } from '@/lib/types';

function usePerson(id: number | null, live: SelectedAthlete | null) {
  const query = useQuery({
    queryKey: ['person', id],
    queryFn: () => archiveAthlete(id!),
    enabled: archiveMode && id !== null,
    staleTime: Infinity,
  });
  return {
    athlete: archiveMode ? query.data ?? null : live,
    loading: query.isLoading,
    invalid: archiveMode && !!id && (query.isError || query.data === null),
  };
}

export default function App() {
  const [selection, setSelection] = useState(() => readSelection(window.location.hash));
  const [live, setLive] = useState<{ a: SelectedAthlete | null; b: SelectedAthlete | null }>({ a: null, b: null });
  useEffect(() => {
    function restore() { setSelection(readSelection(window.location.hash)); }
    window.addEventListener('hashchange', restore);
    return () => window.removeEventListener('hashchange', restore);
  }, []);

  function update(changes: Partial<Selection>) {
    const next = { ...selection, ...changes };
    setSelection(next);
    window.location.hash = selectionHash(next);
  }

  function select(side: 'a' | 'b', person: SelectedAthlete | null) {
    if (!archiveMode) setLive({ ...live, [side]: person });
    update({ [side]: person?.id ?? null, d: null, year: null });
  }

  const a = usePerson(selection.a, live.a);
  const b = usePerson(selection.b, live.b);
  const athleteA = a.athlete;
  const athleteB = b.athlete;
  const single = athleteA ?? athleteB;
  const both = !!athleteA && !!athleteB;
  const same = both && athleteA.id === athleteB.id;
  const resultsA = useAthleteResults(athleteA);
  const resultsB = useAthleteResults(athleteB);
  const loading = a.loading || b.loading || resultsA.isLoading || resultsB.isLoading;
  const failed = resultsA.error || resultsB.error || a.invalid || b.invalid;
  const record = useHeadToHead(resultsA.data, resultsB.data, selection.d, selection.year);
  const singleResults = both ? [] : filterResults(resultsA.data ?? resultsB.data ?? []);
  const years = both ? record?.years ?? [] :
    Array.from(new Set(singleResults.map(r => r.date.slice(0, 4)))).sort().reverse();
  const filtered = singleResults.filter(r => !selection.year || r.date.startsWith(selection.year));
  const disciplines = both ? record?.disciplines ?? [] : Array.from(new Set(filtered.map(r => r.discipline))).sort();
  const ready = !loading && !failed && !same;

  return (
    <div className="min-h-screen">
      <header className="border-b border-border bg-bg-secondary/50 backdrop-blur-sm sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-4 py-4 flex items-center justify-between">
          <h1 className="text-xl font-bold tracking-tight">
            <a href={import.meta.env.BASE_URL}>H2H <span className="text-text-secondary font-normal">Athletics</span></a>
          </h1>
          {(single || failed) && <a href={import.meta.env.BASE_URL} className="text-sm text-text-secondary hover:underline">Start over</a>}
        </div>
      </header>
      <main className="max-w-5xl mx-auto px-4 py-4 sm:py-6 space-y-4 sm:space-y-6">
        {archiveMode && <Coverage />}
        <div className={both ? 'grid grid-cols-2 gap-2 sm:gap-4' : 'grid md:grid-cols-2 gap-4'}>
          <AthleteSearch label="Athlete A" selected={athleteA} color="a"
            onSelect={person => select('a', person)} onClear={() => select('a', null)} />
          <AthleteSearch label="Athlete B" selected={athleteB} color="b"
            onSelect={person => select('b', person)} onClear={() => select('b', null)} />
        </div>
        {failed && <p role="alert">Could not load this selection. Check the link or start over.</p>}
        {loading && <div role="status" className="flex items-center justify-center py-12 gap-2 text-text-secondary">
          <Loader2 className="w-5 h-5 animate-spin" /> Loading results…
        </div>}
        {same && <p role="status">Select two different athletes.</p>}
        {ready && !single && <EmptyState />}
        {ready && single && (
          <div className="space-y-6 animate-slide-in">
            {both && record && <RecordSummary athleteA={athleteA} athleteB={athleteB} record={record} />}
            <div className="flex gap-4 flex-wrap items-center">
              {(years.length > 0 || selection.year) && (
                <select className="input w-auto" aria-label="Year" value={selection.year ?? ''}
                  onChange={e => update({ year: e.target.value || null, d: null })}>
                  <option value="">All years</option>
                  {selection.year && !years.includes(selection.year) && <option>{selection.year}</option>}
                  {years.map(year => <option key={year}>{year}</option>)}
                </select>
              )}
              <DisciplineFilter disciplines={disciplines} selected={selection.d} onSelect={d => update({ d })} />
            </div>
            {both && record && (
              <>
                <MatchupTable matchups={record.matchups} athleteA={athleteA} athleteB={athleteB} />
                {!archiveMode && <MissingRaceButton athleteA={athleteA} athleteB={athleteB} />}
              </>
            )}
            {!both && <AthleteResultsTable results={filtered} disciplineFilter={selection.d}
              athleteName={single.firstname + ' ' + single.lastname} />}
          </div>
        )}
      </main>
    </div>
  );
}
