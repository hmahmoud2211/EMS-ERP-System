import { useTranslation } from 'react-i18next';

import { apiErrorMessage, isApiError } from '@/api';
import { isolateLtr } from '@/localization';

import { StateMessage } from './StateMessage';

export interface ErrorStateProps {
  error: unknown;
  onRetry?: () => void;
}

/**
 * A failed request (DESIGN_SYSTEM §9): what went wrong, a Retry, and the request id for support.
 * It never shows stale or invented data in place of the answer (Rule §19).
 */
export function ErrorState({ error, onRetry }: ErrorStateProps) {
  const { t } = useTranslation();
  const offline = isApiError(error) && (error.kind === 'network' || error.kind === 'timeout');
  const requestId = isApiError(error) ? error.requestId : null;
  return (
    <StateMessage
      icon={offline ? 'cloud-off-outline' : 'alert-circle-outline'}
      title={t(offline ? 'states.offlineTitle' : 'states.errorTitle')}
      message={apiErrorMessage(error, t)}
      action={onRetry && { label: t('actions.retry'), onPress: onRetry }}
      footnote={requestId ? t('states.reference', { reference: isolateLtr(requestId) }) : undefined}
    />
  );
}
