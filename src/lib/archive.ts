import type { AthleteResult, AthleteSearchResult } from './types';

export const archiveMode = !import.meta.env.VITE_CONVEX_URL;
async function load<T>(key: string | number): Promise<T> {
  const res = await fetch(import.meta.env.BASE_URL + 'archive/' + key + '.json');
  if (!res.ok) throw new Error('Archive unavailable');
  return res.json();
}
const normalize = (s: string) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
let index: [string, string][];
export async function searchArchive(text: string): Promise<AthleteSearchResult[]> {
  index ??= await load<[string,string][]>('index');
  const query = normalize(text);
  if (query.length < 2) return [];
  const results: AthleteSearchResult[] = [];
  index.forEach(([name, country], i) => {
    const match = normalize(name);
    if (!match.includes(query)) return;
    const parts = name.split(' ');
    const lastname = parts.pop()!;
    results.push({ id:i+1, firstname:parts.join(' '), lastname, country, birthdate:null, sex:'',
      levenshteinDistance: match === query ? 0 : normalize(lastname) === query ? 1 : 2 });
  });
  return results.sort((a,b) => a.levenshteinDistance - b.levenshteinDistance);
}
type Row = [number,string,string,string,number,string];
export async function archiveResults(id: number): Promise<AthleteResult[]> {
  const shard = await load<Record<number,Row[]>>(id % 128);
  return shard[id].map(([competitionId, discipline, venue, date, place, mark]) => {
    const country = venue.match(/\(([A-Z]{3})\)$/)?.[1] ?? '';
    const parts = venue.replace(/ \([A-Z]{3}\)$/, '').split(', ');
    const competition = parts.shift()!;
    return { competitionId, competition, discipline, date, place, mark, race:'F',
      location: { city:parts.join(', '), country, indoor:false, stadium:null },
      category:'', disciplineCode:discipline, eventId:competitionId, performanceValue:0,
      resultScore:0, wind:null, legal:true, isTechnical:false, records:[] };
  });
}
