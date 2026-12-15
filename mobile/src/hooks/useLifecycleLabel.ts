import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { isLifecycleStatus } from '@/constants/lifecycle';

/** A status's name in the interface language, for rows read out and filters (`LifecycleBadge`). */
export function useLifecycleLabel(): (status: string) => string {
  const { t } = useTranslation();
  return useCallback(
    (status) => (isLifecycleStatus(status) ? t(`lifecycle.${status}`) : status),
    [t],
  );
}
