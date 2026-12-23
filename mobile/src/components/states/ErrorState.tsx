import { useTranslation } from 'react-i18next';

import { apiErrorMessage, isApiError, isNotFound } from '@/api';
import { isolateLtr } from '@/localization';

import type { AppIconName } from '../AppIcon';
import { StateMessage } from './StateMessage';

const LOOKS = {
  offline: { icon: 'cloud-off-outline', title: 'states.offlineTitle' },
  missing: { icon: 'file-search-outline', title: 'states.notFoundTitle' },
  failed: { icon: 'alert-circle-outline', title: 'states.errorTitle' },
} as const satisfies Record<string, { icon: AppIconName; title: string }>;

export interface ErrorStateProps {
  error: unknown;
  onRetry?: () => void;
}

/**
 * A failed request (DESIGN_SYSTEM §9): what went wrong, a Retry, and the request id for support.
 * It never shows stale or invented data in place of the answer (Rule §19). A record that isn't
 * there, or that the API keeps from the user, is missing: trying again can't help.
 */
export function ErrorState({ error, onRetry }: ErrorStateProps) {
  const { t } = useTranslation();
  const offline = isApiError(error) && (error.kind === 'network' || error.kind === 'timeout');
  const missing = isNotFound(error);
  const look = LOOKS[offline ? 'offline' : missing ? 'missing' : 'failed'];
  const requestId = isApiError(error) ? error.requestId : null;
  return (
    <StateMessage
      icon={look.icon}
      title={t(look.title)}
      message={apiErrorMessage(error, t)}
      action={onRetry && !missing ? { label: t('actions.retry'), onPress: onRetry } : undefined}
      footnote={requestId ? t('states.reference', { reference: isolateLtr(requestId) }) : undefined}
    />
  );
}
