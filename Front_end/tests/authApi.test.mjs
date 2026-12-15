import test from 'node:test';
import assert from 'node:assert/strict';
import {
  checkAuthentication,
  getCookie,
  getGoogleSignInUrl,
  logoutSession,
} from '../src/lib/authApi.js';

function jsonResponse(status, body) {
  return {
    ok: status >= 200 && status < 300,
    status,
    async json() {
      return body;
    },
  };
}

test('getCookie parses matching cookie values safely', () => {
  const cookies = 'other=1; dayloom_csrf=abc%20123; another=xyz';
  assert.equal(getCookie('dayloom_csrf', cookies), 'abc 123');
  assert.equal(getCookie('missing', cookies), '');
});

test('checkAuthentication succeeds immediately when /auth/me returns 200', async () => {
  const calls = [];
  const fakeUser = { id: 'u-1', email: 'user@example.com', full_name: 'Chakshu', avatar_url: null };
  const fakeFetch = async (url, init) => {
    calls.push({ url, init });
    return jsonResponse(200, fakeUser);
  };

  const result = await checkAuthentication(fakeFetch, '');

  assert.deepEqual(result, { authenticated: true, user: fakeUser, error: null });
  assert.equal(calls.length, 1);
  assert.equal(calls[0].url, '/api/v1/auth/me');
  assert.equal(calls[0].init.credentials, 'include');
});

test('checkAuthentication refreshes with CSRF token on 401 and retries /auth/me', async () => {
  const calls = [];
  const fakeUser = { id: 'u-2', email: 'refreshed@example.com', full_name: null, avatar_url: null };
  let meAttempts = 0;

  const fakeFetch = async (url, init) => {
    calls.push({ url, init });
    if (url === '/api/v1/auth/me') {
      meAttempts += 1;
      return meAttempts === 1 ? jsonResponse(401, { error: { message: 'Expired' } }) : jsonResponse(200, fakeUser);
    }
    if (url === '/api/v1/auth/refresh') {
      return jsonResponse(204, null);
    }
    throw new Error(`Unexpected URL: ${url}`);
  };

  const result = await checkAuthentication(fakeFetch, 'dayloom_csrf=csrf-secret');

  assert.deepEqual(result, { authenticated: true, user: fakeUser, error: null });
  assert.equal(calls.length, 3);
  assert.equal(calls[1].url, '/api/v1/auth/refresh');
  assert.equal(calls[1].init.method, 'POST');
  assert.equal(calls[1].init.credentials, 'include');
  assert.equal(calls[1].init.headers['X-CSRF-Token'], 'csrf-secret');
});

test('checkAuthentication returns unauthenticated when both /auth/me and /auth/refresh fail', async () => {
  const fakeFetch = async () => jsonResponse(401, { error: { message: 'Authentication required' } });

  const result = await checkAuthentication(fakeFetch, 'dayloom_csrf=csrf-secret');

  assert.deepEqual(result, { authenticated: false, user: null, error: null });
});

test('checkAuthentication surfaces server errors cleanly without hanging', async () => {
  const fakeFetch = async () =>
    jsonResponse(503, { error: { message: 'Application authentication is not configured' } });

  const result = await checkAuthentication(fakeFetch, '');

  assert.deepEqual(result, {
    authenticated: false,
    user: null,
    error: 'Application authentication is not configured',
  });
});

test('logoutSession posts to /api/v1/auth/logout with CSRF header', async () => {
  const calls = [];
  const fakeFetch = async (url, init) => {
    calls.push({ url, init });
    return jsonResponse(204, null);
  };

  await logoutSession(fakeFetch, 'dayloom_csrf=logout-csrf');

  assert.equal(calls.length, 1);
  assert.equal(calls[0].url, '/api/v1/auth/logout');
  assert.equal(calls[0].init.method, 'POST');
  assert.equal(calls[0].init.credentials, 'include');
  assert.equal(calls[0].init.headers['X-CSRF-Token'], 'logout-csrf');
  assert.equal(getGoogleSignInUrl(), '/api/v1/auth/google');
});
