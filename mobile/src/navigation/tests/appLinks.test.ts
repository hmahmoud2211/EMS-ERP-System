import { appLinkRoute } from '../appLinks';

const ID = '0199f0a0-0000-7000-8000-000000000001';

describe('links from the API', () => {
  it('opens the routes it may, with the record’s id', () => {
    expect(appLinkRoute(`/requests/${ID}`)).toEqual({
      pathname: '/requests/[requestId]',
      params: { requestId: ID },
    });
    expect(appLinkRoute(`/requests/tasks/${ID}`)).toEqual({
      pathname: '/requests/tasks/[taskId]',
      params: { taskId: ID },
    });
    expect(appLinkRoute(`/documents/${ID}`)).toEqual({
      pathname: '/documents/[documentId]',
      params: { documentId: ID },
    });
    expect(appLinkRoute('/requests/unassigned')).toBe('/requests/unassigned');
  });

  it.each([
    null,
    undefined,
    '',
    '/admin/users',
    `/requests/${ID}/edit`,
    `/requests/${ID}?then=/admin/users`,
    `https://example.test/requests/${ID}`,
    '/requests/../admin/users',
  ])('opens nothing for %s', (link) => {
    expect(appLinkRoute(link)).toBeNull();
  });
});
