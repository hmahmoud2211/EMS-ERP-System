/**
 * Every route the app opens by name (Rule §15). Navigation, redirects, and deep links use these,
 * never typed-out paths; a test checks that each has a route file in `app/` (D-080).
 */
export const ROUTES = {
  startup: '/',
  login: '/login',
  mfa: '/mfa',
  forgotPassword: '/forgot-password',
  // Opened from the emails' links (`emserp://…?token=`), signed in or not.
  resetPassword: '/reset-password',
  verifyEmail: '/verify-email',
  changePasswordRequired: '/change-password-required',
  home: '/home',
  work: '/work',
  more: '/more',
  profile: '/profile',
  editContact: '/profile/edit',
  about: '/about',
  preferences: '/settings/preferences',
  timeZone: '/settings/preferences/time-zone',
  security: '/settings/security',
  changePassword: '/settings/security/password',
  twoStep: '/settings/security/two-step',
  sessions: '/settings/security/sessions',
} as const;

export type AppRoute = (typeof ROUTES)[keyof typeof ROUTES];
