import { newIdempotencyKey } from '../idempotency';
import { resolveApiBaseUrl } from '../config';

describe('resolveApiBaseUrl', () => {
  it('uses the configured URL without a trailing slash', () => {
    expect(resolveApiBaseUrl('https://erp.example.test/api/v1/', false)).toBe(
      'https://erp.example.test/api/v1',
    );
  });

  it('falls back to the local API in development only', () => {
    expect(resolveApiBaseUrl(undefined, true)).toBe('http://localhost:8000/api/v1');
    expect(() => resolveApiBaseUrl(undefined, false)).toThrow('EXPO_PUBLIC_API_URL is not set');
    expect(() => resolveApiBaseUrl('  ', false)).toThrow('is not set');
  });

  it('refuses plain HTTP outside development', () => {
    expect(() => resolveApiBaseUrl('http://erp.example.test/api/v1', false)).toThrow('HTTPS');
    expect(resolveApiBaseUrl('http://192.168.1.5:8000/api/v1', true)).toBe(
      'http://192.168.1.5:8000/api/v1',
    );
  });
});

describe('newIdempotencyKey', () => {
  it('makes a new UUID for each action', () => {
    const first = newIdempotencyKey();
    expect(first).toMatch(/^[0-9a-f-]{36}$/);
    expect(newIdempotencyKey()).not.toBe(first);
  });
});
