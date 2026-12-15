import {
  AxiosError,
  type AxiosAdapter,
  type AxiosResponse,
  type InternalAxiosRequestConfig,
} from 'axios';

export interface MockAnswer {
  status: number;
  data?: unknown;
  headers?: Record<string, string>;
}

export type MockHandler = (
  config: InternalAxiosRequestConfig,
) => MockAnswer | Promise<MockAnswer> | 'network-error' | 'timeout';

/** An Axios transport that answers from `handler` and records every request it sees. */
export function mockTransport(handler: MockHandler) {
  const requests: InternalAxiosRequestConfig[] = [];
  const adapter: AxiosAdapter = async (config) => {
    requests.push(config);
    const answer = await handler(config);
    if (answer === 'network-error') {
      throw new AxiosError('Network Error', AxiosError.ERR_NETWORK, config);
    }
    if (answer === 'timeout') {
      throw new AxiosError('timeout exceeded', AxiosError.ECONNABORTED, config);
    }
    const response: AxiosResponse = {
      data: answer.data ?? null,
      status: answer.status,
      statusText: String(answer.status),
      headers: answer.headers ?? {},
      config,
    };
    if (config.validateStatus?.(answer.status) === false) {
      throw new AxiosError('Request failed', AxiosError.ERR_BAD_RESPONSE, config, null, response);
    }
    return response;
  };
  return { adapter, requests };
}

/** The API's error envelope (API_CONVENTIONS §7). */
export function envelope(code: string, message = code, details: unknown[] = []) {
  return { error: { code, message, details, request_id: 'req-1' } };
}
