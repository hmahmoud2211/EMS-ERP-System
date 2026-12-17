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

  it('finds the local API on the machine that Expo serves the app from', () => {
    expect(resolveApiBaseUrl(undefined, true, '192.168.1.5:8081')).toBe(
      'http://192.168.1.5:8000/api/v1',
    );
    expect(resolveApiBaseUrl('', true, 'dev-machine.local:8081')).toBe(
      'http://dev-machine.local:8000/api/v1',
    );
    expect(resolveApiBaseUrl('http://10.0.2.2:8000/api/v1', true, '192.168.1.5:8081')).toBe(
      'http://10.0.2.2:8000/api/v1',
    );
  });

  it('looks for no API behind a tunnel, and for none of this in a release', () => {
    expect(resolveApiBaseUrl(undefined, true, 'abc-8081.exp.direct')).toBe(
      'http://localhost:8000/api/v1',
    );
    expect(() => resolveApiBaseUrl(undefined, false, '192.168.1.5:8081')).toThrow('is not set');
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
