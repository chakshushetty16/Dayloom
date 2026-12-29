import { buildCsrfHeaders, fetchWithRefresh, readErrorMessage } from './authApi.js';

async function throwResponseError(response, fallback) {
  const err = new Error(await readErrorMessage(response, fallback));
  err.status = response.status;
  throw err;
}

export async function listCollections(
  { collectionType, q, page = 1, pageSize = 25 } = {},
  fetchImpl = globalThis.fetch,
  cookieSource
) {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  if (collectionType) params.set('collection_type', collectionType);
  if (q) params.set('q', q);

  const response = await fetchWithRefresh(
    `/api/v1/memories/collections?${params.toString()}`,
    { method: 'GET', headers: { Accept: 'application/json' } },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not load journal collections.');
  }
  return response.json();
}

export async function createCollection(payload, fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    '/api/v1/memories/collections',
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
    await throwResponseError(response, 'Could not create journal collection.');
  }
  return response.json();
}

export async function listMemories(
  { collectionId, collectionType, q, page = 1, pageSize = 25 } = {},
  fetchImpl = globalThis.fetch,
  cookieSource
) {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  if (collectionId) params.set('collection_id', collectionId);
  if (collectionType) params.set('collection_type', collectionType);
  if (q) params.set('q', q);

  const response = await fetchWithRefresh(
    `/api/v1/memories/items?${params.toString()}`,
    { method: 'GET', headers: { Accept: 'application/json' } },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not load memories.');
  }
  return response.json();
}

export async function createMemory(payload, fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    '/api/v1/memories/items',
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
    await throwResponseError(response, 'Could not save memory.');
  }
  return response.json();
}

export async function getMemory(memoryId, fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    `/api/v1/memories/items/${encodeURIComponent(memoryId)}`,
    { method: 'GET', headers: { Accept: 'application/json' } },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not load memory details.');
  }
  return response.json();
}

export async function attachMemoryMedia(
  memoryId,
  mediaIds,
  fetchImpl = globalThis.fetch,
  cookieSource
) {
  const response = await fetchWithRefresh(
    `/api/v1/memories/items/${encodeURIComponent(memoryId)}/media`,
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        ...buildCsrfHeaders(cookieSource),
      },
      body: JSON.stringify({ media_ids: mediaIds }),
    },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not attach media to memory.');
  }
  return response.json();
}

export async function listMemoryAnswers(memoryId, fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    `/api/v1/memories/items/${encodeURIComponent(memoryId)}/answers`,
    { method: 'GET', headers: { Accept: 'application/json' } },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not load memory questions.');
  }
  return response.json();
}

export async function createMemoryQuestion(
  memoryId,
  payload,
  fetchImpl = globalThis.fetch,
  cookieSource
) {
  const response = await fetchWithRefresh(
    `/api/v1/memories/items/${encodeURIComponent(memoryId)}/questions`,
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
    await throwResponseError(response, 'Could not add question.');
  }
  return response.json();
}

export async function putQuestionAnswer(
  questionId,
  answerText,
  answerData = null,
  fetchImpl = globalThis.fetch,
  cookieSource
) {
  const response = await fetchWithRefresh(
    `/api/v1/memories/questions/${encodeURIComponent(questionId)}/answer`,
    {
      method: 'PUT',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        ...buildCsrfHeaders(cookieSource),
      },
      body: JSON.stringify({ answer_text: answerText, answer_data: answerData }),
    },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    await throwResponseError(response, 'Could not save answer.');
  }
  return response.json();
}

/**
 * Normalizes a selected date to match backend collection range constraints:
 * - day: exact date
 * - week: Monday of that week through Sunday
 * - month: 1st through last day of that month
 * - trip: exact start date (optional end_date >= start_date)
 */
export function buildCollectionDateRange(collectionType, selectedDate, endDate = '') {
  const [y, m, d] = (selectedDate || '').split('-').map(Number);
  if (!y || !m || !d) {
    return { start_date: selectedDate, end_date: endDate || null };
  }
  const pad = (n) => String(n).padStart(2, '0');
  const format = (dt) => `${dt.getUTCFullYear()}-${pad(dt.getUTCMonth() + 1)}-${pad(dt.getUTCDate())}`;

  if (collectionType === 'week') {
    const dt = new Date(Date.UTC(y, m - 1, d));
    const dayOfWeek = dt.getUTCDay(); // 0=Sun..6=Sat
    const mondayOffset = dayOfWeek === 0 ? -6 : 1 - dayOfWeek;
    const monday = new Date(dt);
    monday.setUTCDate(dt.getUTCDate() + mondayOffset);
    const sunday = new Date(monday);
    sunday.setUTCDate(monday.getUTCDate() + 6);
    return { start_date: format(monday), end_date: format(sunday) };
  }

  if (collectionType === 'month') {
    const first = new Date(Date.UTC(y, m - 1, 1));
    const last = new Date(Date.UTC(y, m, 0));
    return { start_date: format(first), end_date: format(last) };
  }

  if (collectionType === 'trip') {
    return {
      start_date: selectedDate,
      end_date: endDate && endDate >= selectedDate ? endDate : selectedDate,
    };
  }

  return { start_date: selectedDate, end_date: selectedDate };
}
