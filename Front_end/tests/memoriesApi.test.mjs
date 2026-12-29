import test from 'node:test';
import assert from 'node:assert/strict';
import {
  attachMemoryMedia,
  buildCollectionDateRange,
  createCollection,
  createMemory,
  putQuestionAnswer,
} from '../src/lib/memoriesApi.js';

function jsonResponse(status, body) {
  return {
    ok: status >= 200 && status < 300,
    status,
    async json() {
      return body;
    },
  };
}

test('buildCollectionDateRange computes Monday-Sunday weeks and full calendar months', () => {
  assert.deepEqual(buildCollectionDateRange('day', '2026-12-29'), {
    start_date: '2026-12-29',
    end_date: '2026-12-29',
  });
  // 2026-12-29 is Tuesday -> Monday 2026-12-28 to Sunday 2027-01-03
  assert.deepEqual(buildCollectionDateRange('week', '2026-12-29'), {
    start_date: '2026-12-28',
    end_date: '2027-01-03',
  });
  // 2026-12-27 is Sunday -> Monday 2026-12-21 to Sunday 2026-12-27
  assert.deepEqual(buildCollectionDateRange('week', '2026-12-27'), {
    start_date: '2026-12-21',
    end_date: '2026-12-27',
  });
  // December 2026 has 31 days
  assert.deepEqual(buildCollectionDateRange('month', '2026-12-15'), {
    start_date: '2026-12-01',
    end_date: '2026-12-31',
  });
  // Trip clamps end_date >= start_date
  assert.deepEqual(buildCollectionDateRange('trip', '2026-12-20', '2026-12-10'), {
    start_date: '2026-12-20',
    end_date: '2026-12-20',
  });
  assert.deepEqual(buildCollectionDateRange('trip', '2026-12-20', '2026-12-25'), {
    start_date: '2026-12-20',
    end_date: '2026-12-25',
  });
});

test('memory and collection mutations send CSRF header and expected payloads', async () => {
  const calls = [];
  const fakeFetch = async (url, init) => {
    calls.push({ url, method: init.method, headers: init.headers, body: JSON.parse(init.body) });
    return jsonResponse(201, { id: 'id-1' });
  };

  await createCollection(
    { title: 'Week', collection_type: 'week', start_date: '2026-12-28', end_date: '2027-01-03' },
    fakeFetch,
    'dayloom_csrf=csrf-mem'
  );
  await createMemory({ title: 'Park', memory_date: '2026-12-29' }, fakeFetch, 'dayloom_csrf=csrf-mem');
  await attachMemoryMedia('mem-1', ['a', 'b'], fakeFetch, 'dayloom_csrf=csrf-mem');
  await putQuestionAnswer('q-1', 'Great afternoon', null, fakeFetch, 'dayloom_csrf=csrf-mem');

  assert.equal(calls[0].url, '/api/v1/memories/collections');
  assert.equal(calls[0].headers['X-CSRF-Token'], 'csrf-mem');
  assert.equal(calls[1].url, '/api/v1/memories/items');
  assert.equal(calls[2].url, '/api/v1/memories/items/mem-1/media');
  assert.deepEqual(calls[2].body, { media_ids: ['a', 'b'] });
  assert.equal(calls[3].url, '/api/v1/memories/questions/q-1/answer');
  assert.equal(calls[3].method, 'PUT');
  assert.equal(calls[3].body.answer_text, 'Great afternoon');
});
