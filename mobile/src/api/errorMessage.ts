import type { TFunction } from 'i18next';

import { isApiError } from './errors';

/**
 * What to tell the user about a failed request. The API's message is already in the request's
 * language and covers every module's codes (D-079); the app's own text covers failures that
 * never reached the API or got no error envelope.
 */
export function apiErrorMessage(error: unknown, t: TFunction): string {
  if (!isApiError(error)) return t('errors.unexpected');
  if (error.serverMessage) return error.serverMessage;
  if (error.kind === 'network') return t('errors.network');
  if (error.kind === 'timeout') return t('errors.timeout');
  if (error.status !== null && error.status >= 500) return t('errors.server');
  return t('errors.unexpected');
}

/** The same, with the first problem the API names, for where no field of a form shows it. */
export function apiProblemMessage(error: unknown, t: TFunction): string {
  const [problem] = isApiError(error) ? error.details : [];
  const message = apiErrorMessage(error, t);
  return problem ? `${message} ${problem.message}` : message;
}
