import { useTranslation } from 'react-i18next';

import { useSessionSummary } from '@/hooks/useSessionSummary';
import { usePermissions } from '@/permissions';

import { VIEW } from './useCrmQueries';

/** "Mine" among what a user sees of the CRM; null for whoever sees only their own anyway. */
export function useMine() {
  const { t } = useTranslation();
  const { scopeOf } = usePermissions();
  const userId = useSessionSummary()?.userId ?? '';
  if (scopeOf(VIEW) === 'own') return null;
  return { value: 'mine', label: t('crm.mine'), filters: { owner_user_id: userId } };
}
