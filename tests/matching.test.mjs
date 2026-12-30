import { test } from 'node:test';
import assert from 'node:assert/strict';
import { buildHeadToHead } from '../src/lib/matching.ts';

const a = { discipline: 'One Mile', competitionId: 12, date: '2022-05-28', race: 'F', place: 5 };
const b = { ...a, place: 6 };

test('a shared final counts once, based on finishing place', () => {
  const record = buildHeadToHead([a], [b]);
  assert.equal(record.winsA, 1);
  assert.equal(record.total, 1);
  assert.equal(buildHeadToHead([b], [a]).winsB, 1);
  assert.equal(buildHeadToHead([a], [{ ...b, place: 5 }]).ties, 1);
});

test('a different meet, event, date or a heat cannot count as the same final', () => {
  for (const diff of [{ competitionId: 13 }, { discipline: '1500 Metres' }, { date: '2022-05-29' }, { race: 'H1' }]) {
    assert.equal(buildHeadToHead([a], [{ ...b, ...diff }]).total, 0);
  }
});
