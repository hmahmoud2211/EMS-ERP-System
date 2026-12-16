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

  it('opens the part of an employee’s profile a reminder is about', () => {
    expect(appLinkRoute(`/directory/${ID}`)).toEqual({
      pathname: '/employees/[employeeId]',
      params: { employeeId: ID },
    });
    for (const tab of ['contracts', 'career']) {
      expect(appLinkRoute(`/directory/${ID}/${tab}`)).toEqual({
        pathname: '/employees/[employeeId]',
        params: { employeeId: ID, tab },
      });
    }
    expect(appLinkRoute('/profile/employment/career')).toEqual({
      pathname: '/profile/employment',
      params: { tab: 'career' },
    });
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
    `/directory/${ID}/bank-accounts`,
    `/directory/${ID}/contracts/${ID}`,
    '/profile/employment/contact-details',
  ])('opens nothing for %s', (link) => {
    expect(appLinkRoute(link)).toBeNull();
  });
});
