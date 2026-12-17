import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { opportunitiesApi } from '../api/crmApi';
import { opportunities, PIPELINE_KEYS, VIEW } from './useCrmQueries';

/** One opportunity, and what the user may do with it (D-122). */
export function useOpportunityScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const { opportunityId = '' } = useLocalSearchParams<{ opportunityId: string }>();
  const allowed = can(VIEW);
  const query = opportunities.useOne(opportunityId, allowed);
  const opportunity = query.data;
  const params = { opportunityId };
  const removing = useDeleteAction({
    send: opportunitiesApi.remove,
    refresh: PIPELINE_KEYS,
    record: opportunity?.can_delete ? opportunity : null,
    name: opportunity?.title ?? '',
    message: t('crm.opportunities.deleteMessage'),
    onDeleted: () => goBack(ROUTES.pipeline),
  });
  const actions: ActionItem[] = [];
  if (opportunity?.can_update) {
    actions.push({
      key: 'move',
      label: t('crm.opportunities.actions.move'),
      icon: 'swap-horizontal',
      onPress: () => router.push({ pathname: ROUTES.moveOpportunity, params }),
    });
    // What is won or lost changes only by opening it again.
    if (opportunity.stage.outcome === 'open') {
      actions.push({
        key: 'edit',
        label: t('actions.edit'),
        icon: 'pencil-outline',
        onPress: () => router.push({ pathname: ROUTES.editOpportunity, params }),
      });
    }
  }
  return { allowed, query, opportunity, actions: [...actions, ...removing] };
}
