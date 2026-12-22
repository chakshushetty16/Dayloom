import { apiUrl, buildCsrfHeaders, readErrorMessage, refreshSession } from './authApi.js';

async function fetchWithRefresh(path, init = {}, fetchImpl = globalThis.fetch, cookieSource) {
  let response = await fetchImpl(apiUrl(path), {
    credentials: 'include',
    ...init,
  });

  if (response.status === 401) {
    const refreshed = await refreshSession(fetchImpl, cookieSource);
    if (refreshed) {
      const nextHeaders = { ...(init.headers || {}), ...buildCsrfHeaders(cookieSource) };
      response = await fetchImpl(apiUrl(path), {
        credentials: 'include',
        ...init,
        headers: nextHeaders,
      });
    }
  }

  return response;
}

export async function getDriveStatus(fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    '/api/v1/integrations/google/drive/status',
    { method: 'GET', headers: { Accept: 'application/json' } },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    throw new Error(await readErrorMessage(response, 'Could not check Google Drive status.'));
  }
  return response.json();
}

export async function prepareDriveConnectUrl(fetchImpl = globalThis.fetch, cookieSource) {
  // Ensure the access cookie is fresh before top-level browser navigation to /drive/connect.
  const check = await fetchImpl(apiUrl('/api/v1/auth/me'), {
    method: 'GET',
    credentials: 'include',
    headers: { Accept: 'application/json' },
  });
  if (check.status === 401) {
    await refreshSession(fetchImpl, cookieSource);
  }
  return apiUrl('/api/v1/integrations/google/drive/connect');
}

export async function disconnectDrive(fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    '/api/v1/integrations/google/drive/disconnect',
    {
      method: 'POST',
      headers: { Accept: 'application/json', ...buildCsrfHeaders(cookieSource) },
    },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    throw new Error(await readErrorMessage(response, 'Could not disconnect Google Drive.'));
  }
  return response.json();
}

export async function listDriveMedia(
  { category = 'photo', page = 1, pageSize = 24 } = {},
  fetchImpl = globalThis.fetch,
  cookieSource
) {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  if (category) {
    params.set('category', category);
  }

  const response = await fetchWithRefresh(
    `/api/v1/media?${params.toString()}`,
    { method: 'GET', headers: { Accept: 'application/json' } },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    throw new Error(await readErrorMessage(response, 'Could not load Drive media.'));
  }
  return response.json();
}

function createIdempotencyKey() {
  if (typeof globalThis.crypto?.randomUUID === 'function') {
    return `upload-${globalThis.crypto.randomUUID()}`;
  }
  return `upload-${Date.now()}-${Math.random().toString(36).slice(2, 12)}`;
}

export async function uploadDriveMedia(
  file,
  { idempotencyKey = createIdempotencyKey() } = {},
  fetchImpl = globalThis.fetch,
  cookieSource
) {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetchWithRefresh(
    '/api/v1/media/upload',
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Idempotency-Key': idempotencyKey,
        ...buildCsrfHeaders(cookieSource),
      },
      body: formData,
    },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    throw new Error(await readErrorMessage(response, `Failed to upload ${file?.name || 'file'}.`));
  }
  return response.json();
}

export async function deleteDriveMedia(mediaId, fetchImpl = globalThis.fetch, cookieSource) {
  const response = await fetchWithRefresh(
    `/api/v1/media/${encodeURIComponent(mediaId)}`,
    {
      method: 'DELETE',
      headers: buildCsrfHeaders(cookieSource),
    },
    fetchImpl,
    cookieSource
  );
  if (!response.ok) {
    throw new Error(await readErrorMessage(response, 'Could not delete media item.'));
  }
}

export function getDriveMediaPreviewUrl(mediaId) {
  return apiUrl(`/api/v1/media/${encodeURIComponent(mediaId)}/preview`);
}
