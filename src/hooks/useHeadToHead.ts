import { useMemo } from 'react';
import type { AthleteResult } from '@/lib/types';
import { buildHeadToHead } from '@/lib/matching';

export function useHeadToHead(
  resultsA: AthleteResult[] | undefined,
  resultsB: AthleteResult[] | undefined,
  event: string | null,
  year: string | null
) {
  return useMemo(() => {
    if (!resultsA || !resultsB) return null;
    const all = buildHeadToHead(resultsA, resultsB).matchups;
    const years = Array.from(new Set(all.map(m => m.date.slice(0, 4))));
    const byYear = all.filter(m => !year || m.date.startsWith(year));
    const disciplines = Array.from(new Set(byYear.map(m => m.discipline))).sort();
    const matchups = byYear.filter(m => !event || m.discipline === event);
    const winsA = matchups.filter(m => m.winner === 'a').length;
    const winsB = matchups.filter(m => m.winner === 'b').length;
    return { years, disciplines, matchups, total: matchups.length, winsA, winsB, ties: matchups.length - winsA - winsB };
  }, [resultsA, resultsB, event, year]);
}
