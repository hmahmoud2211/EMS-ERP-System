import { envelope, type MockHandler, mockTransport } from './mockTransport';

let current: MockHandler = () => ({ status: 404, data: envelope('not_found') });
const transport = mockTransport((config) => current(config));

/** Every request the mocked API has seen since the last `answerApi`. */
export const apiRequests = transport.requests;

/** The requests to one method and path, such as `requestsTo('post', '/users')`. */
export function requestsTo(method: string, url: string) {
  return transport.requests.filter((request) => request.method === method && request.url === url);
}

/** Sets how the mocked API answers, and forgets the requests seen so far. */
export function answerApi(handler: MockHandler): void {
  current = handler;
  transport.requests.length = 0;
}

/**
 * `@/api/client` with the app's real client on a mock transport. Use it as
 * `jest.mock('@/api/client', () => jest.requireActual('@tests/utils/mockApi').mockApiModule())`.
 */
export function mockApiModule() {
  const actual = jest.requireActual<typeof import('@/api/client')>('@/api/client');
  const api = actual.createApiClient({
    baseURL: 'https://api.example.test/api/v1',
    adapter: transport.adapter,
  });
  return { ...actual, api, apiClient: api.http };
}
