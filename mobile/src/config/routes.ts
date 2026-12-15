/**
 * Every route the app opens by name (Rule §15). Navigation, redirects, and deep links use these,
 * never typed-out paths; a test checks that each has a route file in `app/` (D-080).
 */
export const ROUTES = {
  startup: '/',
  login: '/login',
  mfa: '/mfa',
  home: '/home',
  work: '/work',
  more: '/more',
} as const;

export type AppRoute = (typeof ROUTES)[keyof typeof ROUTES];
