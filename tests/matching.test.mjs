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

test('duplicate, non-finisher, relay and split-final records cannot inflate wins', () => {
  assert.equal(buildHeadToHead([a, a], [b, b]).total, 1);
  for (const place of [null, undefined, 0, -1, 999, 1.5]) {
    assert.equal(buildHeadToHead([a], [{ ...b, place }]).total, 0);
  }
  assert.equal(buildHeadToHead([{ ...a, race: 'F1' }], [{ ...b, race: 'F2' }]).total, 0);
  for (const discipline of ['4 × 400 Metres', '4x100', 'Medley Relay']) {
    assert.equal(buildHeadToHead([{ ...a, discipline }], [{ ...b, discipline }]).total, 0);
  }
});
