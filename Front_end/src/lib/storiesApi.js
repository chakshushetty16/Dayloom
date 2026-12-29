import { buildCsrfHeaders, fetchWithRefresh, readErrorMessage } from './authApi.js';

async function throwResponseError(response, fallback) {
  const err = new Error(await readErrorMessage(response, fallback));
  err.status = response.status;
  throw err;
}

function createIdempotencyKey(prefix = 'story') {
  if (typeof globalThis.crypto?.randomUUID === 'function') {
    return `${prefix}-${globalThis.crypto.randomUUID()}`;
  }
  return `${prefix}-${Date.now()}-${Math.random().toString(36).slice(2, 12)}`;
}

export async function getAiStatus(fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    '/api/v1/stories/ai/status',
    { method: 'GET', headers: { Accept: 'application/json' } },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not check AI provider status.');
  }
  return response.json();
}

export async function previewStoryContext(
  { memoryItemId, collectionId } = {},
  fetchImpl = globalThis.fetch,
  cookieSource
) {
  const params = new URLSearchParams();
  if (memoryItemId) params.set('memory_item_id', memoryItemId);
  if (collectionId) params.set('collection_id', collectionId);

  const response = await fetchWithRefresh(
    `/api/v1/stories/context?${params.toString()}`,
    { method: 'GET', headers: { Accept: 'application/json' } },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not preview story context.');
  }
  return response.json();
}

export async function createStoryDraft(payload, fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    '/api/v1/stories/draft',
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        ...buildCsrfHeaders(cookieSource),
      },
      body: JSON.stringify(payload),
    },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not create story draft.');
  }
  return response.json();
}

export async function generateStory(payload, fetchImpl = globalThis.fetch, cookieSource) {
  const body = {
    story_type: 'personal_memory',
    tone: 'natural',
    narration_style: 'first_person',
    length: 'medium',
    language: 'en',
    external_processing_consent: false,
    idempotency_key: payload?.idempotency_key || createIdempotencyKey('story'),
    ...payload,
  };

  const response = await fetchWithRefresh(
    '/api/v1/stories/generate',
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        ...buildCsrfHeaders(cookieSource),
      },
      body: JSON.stringify(body),
    },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not generate story.');
  }
  return response.json();
}

export async function getStoryJob(jobId, fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    `/api/v1/stories/jobs/${encodeURIComponent(jobId)}`,
    { method: 'GET', headers: { Accept: 'application/json' } },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not load story generation job.');
  }
  return response.json();
}

export async function getJob(jobId, fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    `/api/v1/jobs/${encodeURIComponent(jobId)}`,
    { method: 'GET', headers: { Accept: 'application/json' } },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not load generation job.');
  }
  return response.json();
}

export async function listStories(
  { memoryItemId, collectionId, status, page = 1, pageSize = 25 } = {},
  fetchImpl = globalThis.fetch,
  cookieSource
) {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  if (memoryItemId) params.set('memory_item_id', memoryItemId);
  if (collectionId) params.set('collection_id', collectionId);
  if (status) params.set('status', status);

  const response = await fetchWithRefresh(
    `/api/v1/stories?${params.toString()}`,
    { method: 'GET', headers: { Accept: 'application/json' } },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not load stories.');
  }
  return response.json();
}

export async function getStory(storyId, fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    `/api/v1/stories/${encodeURIComponent(storyId)}`,
    { method: 'GET', headers: { Accept: 'application/json' } },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not load story.');
  }
  return response.json();
}

export async function updateStory(storyId, payload, fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    `/api/v1/stories/${encodeURIComponent(storyId)}`,
    {
      method: 'PATCH',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        ...buildCsrfHeaders(cookieSource),
      },
      body: JSON.stringify(payload),
    },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not save story changes.');
  }
  return response.json();
}

export async function deleteStory(storyId, fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    `/api/v1/stories/${encodeURIComponent(storyId)}`,
    {
      method: 'DELETE',
      headers: buildCsrfHeaders(cookieSource),
    },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not delete story.');
  }
}

export async function listStoryRevisions(storyId, fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    `/api/v1/stories/${encodeURIComponent(storyId)}/revisions`,
    { method: 'GET', headers: { Accept: 'application/json' } },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not load story revision history.');
  }
  return response.json();
}

export async function restoreStoryRevision(
  storyId,
  revisionId,
  fetchImpl = globalThis.fetch,
  cookieSource
) {
  const response = await fetchWithRefresh(
    `/api/v1/stories/${encodeURIComponent(storyId)}/revisions/${encodeURIComponent(revisionId)}/restore`,
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        ...buildCsrfHeaders(cookieSource),
      },
    },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not restore revision.');
  }
  return response.json();
}

export async function regenerateStory(
  storyId,
  payload,
  fetchImpl = globalThis.fetch,
  cookieSource
) {
  const response = await fetchWithRefresh(
    `/api/v1/stories/${encodeURIComponent(storyId)}/regenerate`,
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        ...buildCsrfHeaders(cookieSource),
      },
      body: JSON.stringify(payload),
    },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not regenerate story.');
  }
  return response.json();
}

export async function improveStorySection(
  storyId,
  payload,
  fetchImpl = globalThis.fetch,
  cookieSource
) {
  const response = await fetchWithRefresh(
    `/api/v1/stories/${encodeURIComponent(storyId)}/improve-section`,
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        ...buildCsrfHeaders(cookieSource),
      },
      body: JSON.stringify(payload),
    },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not improve section.');
  }
  return response.json();
}
