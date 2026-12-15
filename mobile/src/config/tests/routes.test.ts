import { getMockContext } from 'expo-router/testing-library';

import { ROUTES } from '../routes';

/** The URL a route file serves: groups such as `(auth)` and `index` add nothing to it. */
function urlOf(key: string): string | null {
  const parts = key
    .replace(/^\.\//, '')
    .replace(/\.tsx$/, '')
    .split('/');
  if (parts.at(-1)?.startsWith('_')) return null;
  const path = parts.filter((part) => !/^\(.+\)$/.test(part) && part !== 'index');
  return `/${path.join('/')}`;
}

describe('the route registry (D-080)', () => {
  const served = new Set(getMockContext('./app').keys().map(urlOf));

  it.each(Object.entries(ROUTES))('has a route file for %s', (_name, url) => {
    expect(served).toContain(url);
  });
});
