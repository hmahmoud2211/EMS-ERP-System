import { ApiError } from '../errors';
import { createQueryClient, shouldRetryQuery } from '../queryClient';
import { createQueryKeys } from '../queryKeys';

const failure = (kind: ApiError['kind'], status: number | null = null, code = 'x') =>
  new ApiError({ kind, status, code });

describe('shouldRetryQuery', () => {
  it('retries reads when the network or the server failed', () => {
    expect(shouldRetryQuery(0, failure('network'))).toBe(true);
    expect(shouldRetryQuery(0, failure('timeout'))).toBe(true);
    expect(shouldRetryQuery(1, failure('response', 503))).toBe(true);
  });

  it('stops after two retries', () => {
    expect(shouldRetryQuery(2, failure('network'))).toBe(false);
  });

  it('never retries an answer about the request itself', () => {
    for (const status of [400, 401, 403, 404, 409, 422, 426, 429]) {
      expect(shouldRetryQuery(0, failure('response', status))).toBe(false);
    }
    expect(shouldRetryQuery(0, failure('cancelled'))).toBe(false);
    expect(shouldRetryQuery(0, new Error('bug'))).toBe(false);
  });
});

describe('createQueryClient', () => {
  it('never retries writes on its own', () => {
    const client = createQueryClient();
    expect(client.getDefaultOptions().mutations?.retry).toBe(false);
    expect(client.getDefaultOptions().queries?.retry).toBe(shouldRetryQuery);
  });

  it('fails a write at once offline instead of holding it: there is no sync queue yet', () => {
    // Reads pause offline and resume on reconnecting; a held write could be sent long after the
    // user left the screen, so it fails and says the server can't be reached.
    const client = createQueryClient();
    expect(client.getDefaultOptions().mutations?.networkMode).toBe('always');
    expect(client.getDefaultOptions().queries?.networkMode).toBeUndefined();
  });
});

describe('createQueryKeys', () => {
  const users = createQueryKeys('users');

  it('nests every key under the resource, so one invalidation reaches them all', () => {
    expect(users.all).toEqual(['users']);
    expect(users.lists()).toEqual(['users', 'list']);
    expect(users.list({ status: 'active' })).toEqual(['users', 'list', { status: 'active' }]);
    expect(users.details()).toEqual(['users', 'detail']);
    expect(users.detail('u-1')).toEqual(['users', 'detail', 'u-1']);
  });
});
