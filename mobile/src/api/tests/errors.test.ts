import { AxiosError, CanceledError, type InternalAxiosRequestConfig } from 'axios';

import { createI18n } from '@/localization/i18n';

import { apiErrorMessage } from '../errorMessage';
import { ApiError, toApiError } from '../errors';

const config = { headers: {} } as InternalAxiosRequestConfig;

function answered(status: number, data: unknown, headers: Record<string, string> = {}) {
  const response = { status, data, headers, statusText: '', config };
  return new AxiosError('Request failed', AxiosError.ERR_BAD_RESPONSE, config, null, response);
}

describe('toApiError', () => {
  it('reads the error envelope', () => {
    const error = toApiError(
      answered(422, {
        error: {
          code: 'validation_error',
          message: 'Some fields are invalid.',
          details: [{ field: 'email', code: 'invalid_format', message: 'Enter a valid email.' }],
          request_id: 'req-9',
        },
      }),
    );
    expect(error).toMatchObject({
      kind: 'response',
      status: 422,
      code: 'validation_error',
      serverMessage: 'Some fields are invalid.',
      requestId: 'req-9',
    });
    expect(error.details).toEqual([
      { field: 'email', code: 'invalid_format', message: 'Enter a valid email.', params: {} },
    ]);
  });

  it('falls back to the status when there is no envelope', () => {
    const page = toApiError(answered(502, '<html>Bad gateway</html>', { 'x-request-id': 'r2' }));
    expect(page).toMatchObject({ code: 'internal_error', serverMessage: null, requestId: 'r2' });
    expect(toApiError(answered(404, null)).code).toBe('not_found');
    expect(toApiError(answered(426, {})).code).toBe('client_upgrade_required');
    expect(toApiError(answered(418, { error: { code: '' } })).code).toBe('unexpected_response');
  });

  it('reads Retry-After in seconds', () => {
    const limited = toApiError(answered(429, null, { 'retry-after': '30' }));
    expect(limited.retryAfterSeconds).toBe(30);
    expect(toApiError(answered(429, null, { 'retry-after': 'soon' })).retryAfterSeconds).toBeNull();
  });

  it('tells failures without an answer apart', () => {
    const offline = new AxiosError('Network Error', AxiosError.ERR_NETWORK, config);
    const slow = new AxiosError('timeout', AxiosError.ECONNABORTED, config);
    expect(toApiError(offline)).toMatchObject({ kind: 'network', code: 'network_error' });
    expect(toApiError(slow)).toMatchObject({ kind: 'timeout', code: 'timeout' });
    expect(toApiError(new CanceledError())).toMatchObject({ kind: 'cancelled' });
    expect(toApiError(new TypeError('bug'))).toMatchObject({ kind: 'unexpected' });
  });

  it('returns an ApiError unchanged', () => {
    const error = new ApiError({ kind: 'network', code: 'network_error' });
    expect(toApiError(error)).toBe(error);
  });
});

describe('apiErrorMessage', () => {
  const { t } = createI18n('en');

  it("prefers the API's message, which is in the request's language", () => {
    const error = toApiError(answered(409, { error: { code: 'x.y', message: 'Already exists.' } }));
    expect(apiErrorMessage(error, t)).toBe('Already exists.');
  });

  it("uses the app's text when the API's message is missing", () => {
    const network = new ApiError({ kind: 'network', code: 'network_error' });
    const timeout = new ApiError({ kind: 'timeout', code: 'timeout' });
    const server = new ApiError({ kind: 'response', code: 'internal_error', status: 502 });
    expect(apiErrorMessage(network, t)).toMatch(/connection/);
    expect(apiErrorMessage(timeout, t)).toMatch(/too long/);
    expect(apiErrorMessage(server, t)).toMatch(/on the server/);
    expect(apiErrorMessage(new Error('bug'), t)).toBe('Something went wrong. Try again.');
  });

  it('speaks Arabic in Arabic', () => {
    const network = new ApiError({ kind: 'network', code: 'network_error' });
    expect(apiErrorMessage(network, createI18n('ar').t)).toBe(
      'تعذّر الوصول إلى الخادم. تحقّق من اتصالك وحاول مرة أخرى.',
    );
  });
});
