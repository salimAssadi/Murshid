import assert from 'node:assert/strict';
import test from 'node:test';

import { citationMarkerKey, embedCitationTokens } from './cited-answer.ts';

test('keeps markdown delimiters around a citation marker', () => {
  assert.equal(embedCitationTokens('**21 days [1]**', 1), '**21 days \uE0001\uE001**');
});

test('drops citation markers that have no source', () => {
  assert.equal(embedCitationTokens('Ignore this [9].', 1), 'Ignore this .');
});

test('fallback citation keys stay unique when the same chunk is cited twice', () => {
  const citation = { chunk_id: 1212, document_id: 146 };
  assert.notEqual(citationMarkerKey(citation, 0), citationMarkerKey(citation, 7));
});
