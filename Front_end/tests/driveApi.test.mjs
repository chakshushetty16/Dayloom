import test from 'node:test';
import assert from 'node:assert/strict';
import {
  deleteDriveMedia,
  disconnectDrive,
  getDriveMediaPreviewUrl,
  getDriveStatus,
  listDriveMedia,
  prepareDriveConnectUrl,
  uploadDriveMedia,
} from '../src/lib/driveApi.js';

function jsonResponse(status, body) {
  return {
    ok: status >= 200 && status < 300,
    status,
    async json() {
      return body;
    },
  };
}

test('getDriveStatus fetches Drive status and refreshes on 401', async () => {
  const calls = [];
  let statusCalls = 0;

  const fakeFetch = async (url, init) => {
    calls.push({ url, init });
    if (url === '/api/v1/integrations/google/drive/status') {
      statusCalls += 1;
      return statusCalls === 1
        ? jsonResponse(401, { error: { message: 'Expired' } })
        : jsonResponse(200, { connected: true, status: 'connected', connected_at: '2026-12-15T00:00:00Z' });
    }
    if (url === '/api/v1/auth/refresh') {
      return jsonResponse(204, null);
    }
    throw new Error(`Unexpected URL: ${url}`);
  };

  const result = await getDriveStatus(fakeFetch, 'dayloom_csrf=csrf-123');

  assert.equal(result.connected, true);
  assert.equal(calls.length, 3);
  assert.equal(calls[1].url, '/api/v1/auth/refresh');
  assert.equal(calls[1].init.headers['X-CSRF-Token'], 'csrf-123');
});

test('prepareDriveConnectUrl refreshes expired session before returning connect URL', async () => {
  const calls = [];
  const fakeFetch = async (url, init) => {
    calls.push({ url, init });
    if (url === '/api/v1/auth/me') return jsonResponse(401, {});
    if (url === '/api/v1/auth/refresh') return jsonResponse(204, null);
    throw new Error(`Unexpected URL: ${url}`);
  };

  const connectUrl = await prepareDriveConnectUrl(fakeFetch, 'dayloom_csrf=csrf-abc');

  assert.equal(connectUrl, '/api/v1/integrations/google/drive/connect');
  assert.equal(calls.length, 2);
  assert.equal(calls[1].init.headers['X-CSRF-Token'], 'csrf-abc');
});

test('disconnectDrive sends POST with CSRF header', async () => {
  const calls = [];
  const fakeFetch = async (url, init) => {
    calls.push({ url, init });
    return jsonResponse(200, { connected: false, files_deleted: false });
  };

  const result = await disconnectDrive(fakeFetch, 'dayloom_csrf=csrf-disc');

  assert.deepEqual(result, { connected: false, files_deleted: false });
  assert.equal(calls[0].url, '/api/v1/integrations/google/drive/disconnect');
  assert.equal(calls[0].init.method, 'POST');
  assert.equal(calls[0].init.headers['X-CSRF-Token'], 'csrf-disc');
});

test('listDriveMedia queries photo category and getDriveMediaPreviewUrl encodes id', async () => {
  const calls = [];
  const payload = {
    items: [{ media_id: 'm-1', filename: 'lake.jpg', mime_type: 'image/jpeg', file_size: 1024 }],
    total: 1,
    page: 1,
    page_size: 24,
  };
  const fakeFetch = async (url, init) => {
    calls.push({ url, init });
    return jsonResponse(200, payload);
  };

  const page = await listDriveMedia({ category: 'photo', page: 1, pageSize: 24 }, fakeFetch, '');

  assert.equal(page.total, 1);
  assert.equal(calls[0].url, '/api/v1/media?page=1&page_size=24&category=photo');
  assert.equal(getDriveMediaPreviewUrl('m-1'), '/api/v1/media/m-1/preview');
});

test('uploadDriveMedia posts multipart FormData with Idempotency-Key and CSRF', async () => {
  const calls = [];
  const created = { media_id: 'm-99', filename: 'sunset.png', processing_status: 'uploaded' };
  const fakeFetch = async (url, init) => {
    calls.push({ url, init });
    return jsonResponse(201, created);
  };
  const file = new Blob(['fake-png'], { type: 'image/png' });

  const result = await uploadDriveMedia(
    file,
    { idempotencyKey: 'upload-test-1234' },
    fakeFetch,
    'dayloom_csrf=csrf-up'
  );

  assert.deepEqual(result, created);
  assert.equal(calls[0].url, '/api/v1/media/upload');
  assert.equal(calls[0].init.method, 'POST');
  assert.equal(calls[0].init.headers['Idempotency-Key'], 'upload-test-1234');
  assert.equal(calls[0].init.headers['X-CSRF-Token'], 'csrf-up');
  assert.ok(calls[0].init.body instanceof FormData);
});

test('deleteDriveMedia sends DELETE with CSRF header', async () => {
  const calls = [];
  const fakeFetch = async (url, init) => {
    calls.push({ url, init });
    return jsonResponse(204, null);
  };

  await deleteDriveMedia('media-42', fakeFetch, 'dayloom_csrf=csrf-del');

  assert.equal(calls[0].url, '/api/v1/media/media-42');
  assert.equal(calls[0].init.method, 'DELETE');
  assert.equal(calls[0].init.headers['X-CSRF-Token'], 'csrf-del');
});
