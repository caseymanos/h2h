import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { buildHeadToHead } from '../src/lib/matching.ts';
import { readSelection, selectionHash } from '../src/lib/share.ts';

const read = key => JSON.parse(readFileSync('public/archive/' + key + '.json', 'utf8'));
const index = read('index');
const rows = id => read(id % 128)[id].map(([competitionId, discipline, competition, date, place, mark, source, dateFrom]) =>
  ({ competitionId, discipline, competition, date, place, mark, source, dateFrom, race: 'F' }));

test('published athlete IDs and direct links remain stable', () => {
  assert.deepEqual(index[105], ['Cole HOCKER', 'USA']);
  assert.deepEqual(index[137], ['Cooper TEARE', 'USA']);
  const selected = { a: 106, b: 138, d: 'One Mile', year: '2026' };
  assert.deepEqual(readSelection('#' + selectionHash(selected)), selected);
  assert.equal(readSelection('#a=12x&b=138').a, null);
  assert.equal(readSelection('#b=138').b, 138);
});

test('2026 indoor podiums and full results count once and link to the source', () => {
  const matches = buildHeadToHead(rows(106), rows(138)).matchups;
  const march = matches.filter(m => m.date === '2026-03-01' && m.discipline === '1500 Metres');
  assert.equal(march.length, 1);
  assert.deepEqual(march[0].athleteA, { mark: '3:38.08', place: 5 });
  assert.deepEqual(march[0].athleteB, { mark: '3:38.87', place: 7 });
  assert.ok(march[0].source.startsWith('https://'));
  assert.ok(matches.filter(m => m.date.startsWith('2026')).length >= 6);
  assert.equal(matches.find(m => m.date === '2024-01-20').winner, 'b');
  assert.equal(matches.filter(m => m.date < '2023-07-02').length, 4);
});

test('separate miles in Eugene are distinct even at the same meet', () => {
  const liam = index.findIndex(([name, country]) => name.toLowerCase() === 'liam murphy' && country === 'USA') + 1;
  const mile = row => row.competition === 'Prefontaine Classic' && row.date.startsWith('2026') && row.discipline === 'One Mile';
  const a = rows(106).filter(mile);
  const b = rows(liam).filter(mile);
  assert.equal(a.length, 1);
  assert.equal(b.length, 1);
  assert.notEqual(a[0].competitionId, b[0].competitionId);
  assert.equal(buildHeadToHead(a, b).total, 0);
});

test('known championship results have both marks, provenance, and correct dates', () => {
  const paris = buildHeadToHead(rows(106), rows(274)).matchups.find(m => m.date === '2024-08-06');
  assert.equal(paris.athleteA.mark, '3:27.65');
  assert.equal(paris.athleteB.mark, '3:27.79');
  assert.match(paris.source, /en\.wikipedia\.org\/w\/index\.php\?oldid=\d+$/);
  assert.equal(buildHeadToHead(rows(29438), rows(21973)).matchups.find(m => m.date === '2024-08-08').athleteA.mark, '50.37');
  assert.equal(buildHeadToHead(rows(106), rows(274)).matchups.find(m => m.date === '2026-09-13').winner, 'b');
});

test('archive summary matches the actual rows across all shards', () => {
  const summary = read('summary');
  assert.equal(summary.athletes, index.length);
  const events = new Set();
  const people = new Set();
  const byYear = {};
  let through = '';
  for (let i = 0; i < 128; i++) {
    for (const [id, results] of Object.entries(read(i))) {
      assert.equal(Number(id) % 128, i);
      for (const [key, , , day, place, mark, source] of results) {
        if (key >= 0) continue;
        assert.ok(day > '2023-07-01' && place > 0 && mark && source.startsWith('https://'));
        events.add(key);
        people.add(id);
        if (day > through) through = day;
        const year = day.slice(0, 4);
        byYear[year] = (byYear[year] ?? 0) + 1;
      }
    }
  }
  assert.deepEqual(byYear, summary.byYear);
  assert.equal(events.size, summary.recentEvents);
  assert.equal(people.size, summary.recentAthletes);
  assert.equal(summary.through, through);
});
