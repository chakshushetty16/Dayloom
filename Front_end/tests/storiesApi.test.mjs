import test from 'node:test';
import assert from 'node:assert/strict';
import {
  createStoryDraft,
  deleteStory,
  generateStory,
  getAiStatus,
  getStory,
  getStoryJob,
  improveStorySection,
  listStories,
  listStoryRevisions,
  previewStoryContext,
  regenerateStory,
  restoreStoryRevision,
  updateStory,
} from '../src/lib/storiesApi.js';

function jsonResponse(status, body) {
  return {
    ok: status >= 200 && status < 300,
    status,
    async json() {
      return body;
    },
  };
}

test('getAiStatus fetches /api/v1/stories/ai/status and refreshes on 401', async () => {
  const calls = [];
  let statusCalls = 0;
  const fakeFetch = async (url, init) => {
    calls.push({ url, init });
    if (url === '/api/v1/stories/ai/status') {
      statusCalls += 1;
      return statusCalls === 1
        ? jsonResponse(401, { detail: 'Expired' })
        : jsonResponse(200, { configured: true, healthy: true, provider: 'ollama', model: 'llama3' });
    }
    if (url === '/api/v1/auth/refresh') return jsonResponse(204, null);
    throw new Error(`Unexpected URL: ${url}`);
  };

  const result = await getAiStatus(fakeFetch, 'dayloom_csrf=csrf-1');
  assert.equal(result.provider, 'ollama');
  assert.equal(calls.length, 3);
  assert.equal(calls[1].url, '/api/v1/auth/refresh');
});

test('previewStoryContext encodes memory_item_id and collection_id', async () => {
  const calls = [];
  const fakeFetch = async (url) => {
    calls.push(url);
    return jsonResponse(200, { source_type: 'memory' });
  };

  await previewStoryContext({ memoryItemId: 'mem-123' }, fakeFetch, '');
  await previewStoryContext({ collectionId: 'col-456' }, fakeFetch, '');

  assert.equal(calls[0], '/api/v1/stories/context?memory_item_id=mem-123');
  assert.equal(calls[1], '/api/v1/stories/context?collection_id=col-456');
});

test('generateStory sends POST with CSRF header, defaults, and idempotency key', async () => {
  const calls = [];
  const fakeFetch = async (url, init) => {
    calls.push({ url, init });
    return jsonResponse(202, { story: { id: 's-1' }, job_id: 'j-1', job_status: 'completed' });
  };

  const res = await generateStory(
    { memory_item_id: 'm-1', external_processing_consent: true, idempotency_key: 'story-key-1234' },
    fakeFetch,
    'dayloom_csrf=csrf-gen'
  );

  assert.equal(res.job_id, 'j-1');
  assert.equal(calls[0].url, '/api/v1/stories/generate');
  assert.equal(calls[0].init.method, 'POST');
  assert.equal(calls[0].init.headers['X-CSRF-Token'], 'csrf-gen');
  const body = JSON.parse(calls[0].init.body);
  assert.equal(body.story_type, 'personal_memory');
  assert.equal(body.external_processing_consent, true);
  assert.equal(body.idempotency_key, 'story-key-1234');
});

test('story draft, read, list, update, delete use expected routes and CSRF', async () => {
  const calls = [];
  const fakeFetch = async (url, init) => {
    calls.push({ url, method: init.method, headers: init.headers });
    if (init.method === 'DELETE') return jsonResponse(204, null);
    return jsonResponse(200, { id: 's-1', items: [], total: 0 });
  };

  await createStoryDraft({ title: 'Draft', content: { title: 'Draft', sections: [] } }, fakeFetch, 'dayloom_csrf=tok');
  await listStories({ status: 'completed', page: 2, pageSize: 10 }, fakeFetch, 'dayloom_csrf=tok');
  await getStory('s-1', fakeFetch, 'dayloom_csrf=tok');
  await getStoryJob('j-9', fakeFetch, 'dayloom_csrf=tok');
  await updateStory('s-1', { title: 'Updated' }, fakeFetch, 'dayloom_csrf=tok');
  await deleteStory('s-1', fakeFetch, 'dayloom_csrf=tok');

  assert.equal(calls[0].url, '/api/v1/stories/draft');
  assert.equal(calls[0].headers['X-CSRF-Token'], 'tok');
  assert.equal(calls[1].url, '/api/v1/stories?page=2&page_size=10&status=completed');
  assert.equal(calls[2].url, '/api/v1/stories/s-1');
  assert.equal(calls[3].url, '/api/v1/stories/jobs/j-9');
  assert.equal(calls[4].url, '/api/v1/stories/s-1');
  assert.equal(calls[4].method, 'PATCH');
  assert.equal(calls[5].url, '/api/v1/stories/s-1');
  assert.equal(calls[5].method, 'DELETE');
});

test('revisions, restore, regenerate, and improve-section hit Phase 4 endpoints', async () => {
  const calls = [];
  const fakeFetch = async (url, init) => {
    calls.push({ url, method: init.method, body: init.body ? JSON.parse(init.body) : null });
    return jsonResponse(200, {});
  };

  await listStoryRevisions('s-1', fakeFetch, 'dayloom_csrf=tok');
  await restoreStoryRevision('s-1', 'r-2', fakeFetch, 'dayloom_csrf=tok');
  await regenerateStory('s-1', { confirm_overwrite: true }, fakeFetch, 'dayloom_csrf=tok');
  await improveStorySection('s-1', { section_id: 'sec-1', instruction: 'Shorter' }, fakeFetch, 'dayloom_csrf=tok');

  assert.equal(calls[0].url, '/api/v1/stories/s-1/revisions');
  assert.equal(calls[1].url, '/api/v1/stories/s-1/revisions/r-2/restore');
  assert.equal(calls[1].method, 'POST');
  assert.equal(calls[2].url, '/api/v1/stories/s-1/regenerate');
  assert.equal(calls[2].body.confirm_overwrite, true);
  assert.equal(calls[3].url, '/api/v1/stories/s-1/improve-section');
  assert.equal(calls[3].body.section_id, 'sec-1');
});

test('error responses preserve status code and parse Pydantic detail arrays', async () => {
  const fakeFetch = async () =>
    jsonResponse(422, { detail: [{ msg: 'Provide exactly one of memory_item_id or collection_id' }] });

  await assert.rejects(
    () => generateStory({}, fakeFetch, ''),
    (err) => err.status === 422 && err.message.includes('exactly one')
  );
});
