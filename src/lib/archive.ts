import type { AthleteResult, AthleteSearchResult } from './types';

// The legacy proxy is separate from the public index and uses different IDs.
export const archiveMode = !(import.meta.env.VITE_CONVEX_URL && import.meta.env.VITE_USE_LEGACY_API === 'true');

async function load<T>(key: string | number): Promise<T> {
  const res = await fetch(import.meta.env.BASE_URL + 'archive/' + key + '.json');
  if (!res.ok) throw new Error('Archive unavailable');
  return res.json();
}

type Summary = { through: string; athletes: number; recentEvents: number; recentResults: number };
export const archiveSummary = () => load<Summary>('summary');

const normalize = (s: string) => s.normalize('NFKD')
  .replace(/[\u0300-\u036f]/g, '').toLowerCase()
  .replace(/ø/g, 'o').replace(/ł/g, 'l').replace(/[.’' -]/g, '').trim();

type Entry = [string, string];
let pending: Promise<Entry[]> | undefined;
function getIndex() {
  pending ??= load<Entry[]>('index').catch(error => {
    pending = undefined;
    throw error;
  });
  return pending;
}

function athlete([name, country]: Entry, id: number, score = 0): AthleteSearchResult {
  const parts = name.split(' ');
  const lastname = parts.pop()!;
  return { id, firstname: parts.join(' '), lastname, country, birthdate: null, sex: '', levenshteinDistance: score };
}

export async function archiveAthlete(id: number) {
  const index = await getIndex();
  return index[id - 1] ? athlete(index[id - 1], id) : null;
}

let words: { full: string; last: string }[];
export async function searchArchive(text: string): Promise<AthleteSearchResult[]> {
  const query = normalize(text);
  if (query.length < 2) return [];
  const index = await getIndex();
  words ??= index.map(([name]) => ({ full: normalize(name), last: normalize(name.slice(name.lastIndexOf(' ') + 1)) }));
  const results: AthleteSearchResult[] = [];
  words.forEach(({ full, last }, i) => {
    if (!full.includes(query)) return;
    const score = full === query ? 0 : last === query ? 1 : last.startsWith(query) ? 2 : full.startsWith(query) ? 3 : 4;
    results.push(athlete(index[i], i + 1, score));
  });
  return results.sort((a, b) => a.levenshteinDistance - b.levenshteinDistance);
}

type Row = [number, string, string, string, number, string, string?, (string | null)?, boolean?];
export async function archiveResults(id: number): Promise<AthleteResult[]> {
  const shard = await load<Record<number, Row[]>>(id % 128);
  if (!shard[id]) throw new Error('Unknown athlete');
  return shard[id].map(([competitionId, discipline, venue, date, place, mark, source, start, indoor]) => {
    const country = source ? '' : venue.match(/\(([A-Z]{3})\)$/)?.[1] ?? '';
    const parts = source ? [venue] : venue.replace(/ \([A-Z]{3}\)$/, '').split(', ');
    const competition = parts.shift()!;
    return {
      competitionId, competition, discipline, date, place, mark, race: 'F',
      source: source ?? 'https://github.com/thomascamminady/world-athletics-database',
      dateFrom: start ?? undefined,
      location: { city: parts.join(', '), country, indoor: !!indoor, stadium: null },
      category: '', disciplineCode: discipline, eventId: competitionId, performanceValue: 0,
      resultScore: 0, wind: null, legal: true, isTechnical: false, records: [],
    };
  });
}
