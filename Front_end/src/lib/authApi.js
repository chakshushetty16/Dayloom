const CSRF_COOKIE_NAME = 'dayloom_csrf';

function getApiBaseUrl() {
  const configured =
    typeof import.meta !== 'undefined' && import.meta.env
      ? import.meta.env.VITE_API_BASE_URL
      : '';
  return (configured || '').replace(/\/$/, '');
}

export function apiUrl(path) {
  return `${getApiBaseUrl()}${path}`;
}

export function getCookie(name, cookieSource = globalThis.document?.cookie ?? '') {
  if (!cookieSource) return '';
  const prefix = `${name}=`;
  for (const rawPart of cookieSource.split(';')) {
    const part = rawPart.trim();
    if (part.startsWith(prefix)) {
      return decodeURIComponent(part.slice(prefix.length));
    }
  }
  return '';
}

export function buildCsrfHeaders(cookieSource = globalThis.document?.cookie ?? '') {
  const csrf = getCookie(CSRF_COOKIE_NAME, cookieSource);
  return csrf ? { 'X-CSRF-Token': csrf } : {};
}

export async function readErrorMessage(response, fallback) {
  try {
    const body = await response.json();
    if (body?.error?.message) return body.error.message;
    if (typeof body?.detail === 'string') return body.detail;
    if (Array.isArray(body?.detail) && body.detail[0]?.msg) {
      return body.detail[0].msg;
    }
  } catch {
    // Non-JSON error bodies fall back to a generic status message.
  }
  return fallback;
}

export async function fetchWithRefresh(path, init = {}, fetchImpl = globalThis.fetch, cookieSource) {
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

export async function fetchCurrentUser(fetchImpl = globalThis.fetch) {
  const response = await fetchImpl(apiUrl('/api/v1/auth/me'), {
    method: 'GET',
    credentials: 'include',
    headers: { Accept: 'application/json' },
  });

  if (response.ok) {
    return { ok: true, status: response.status, user: await response.json() };
  }

  return {
    ok: false,
    status: response.status,
    user: null,
    message: await readErrorMessage(response, 'Unable to verify your session.'),
  };
}

export async function refreshSession(
  fetchImpl = globalThis.fetch,
  cookieSource = globalThis.document?.cookie ?? ''
) {
  const response = await fetchImpl(apiUrl('/api/v1/auth/refresh'), {
    method: 'POST',
    credentials: 'include',
    headers: buildCsrfHeaders(cookieSource),
  });
  return response.ok;
}

/**
 * Checks whether the browser holds a valid Dayloom session, transparently
 * rotating an expired access cookie when a valid refresh session exists.
 */
export async function checkAuthentication(
  fetchImpl = globalThis.fetch,
  cookieSource = globalThis.document?.cookie ?? ''
) {
  try {
    const current = await fetchCurrentUser(fetchImpl);
    if (current.ok) {
      return { authenticated: true, user: current.user, error: null };
    }

    if (current.status === 401) {
      const refreshed = await refreshSession(fetchImpl, cookieSource);
      if (refreshed) {
        const retried = await fetchCurrentUser(fetchImpl);
        if (retried.ok) {
          return { authenticated: true, user: retried.user, error: null };
        }
      }
      return { authenticated: false, user: null, error: null };
    }

    return { authenticated: false, user: null, error: current.message };
  } catch {
    return {
      authenticated: false,
      user: null,
      error: 'Could not reach the authentication server.',
    };
  }
}

export async function logoutSession(
  fetchImpl = globalThis.fetch,
  cookieSource = globalThis.document?.cookie ?? ''
) {
  try {
    await fetchImpl(apiUrl('/api/v1/auth/logout'), {
      method: 'POST',
      credentials: 'include',
      headers: buildCsrfHeaders(cookieSource),
    });
  } catch {
    // Clearing local session state still proceeds if the backend is unreachable.
  }
}

export function getGoogleSignInUrl() {
  return apiUrl('/api/v1/auth/google');
}
