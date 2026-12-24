import { useQueryClient } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';

import { CREATE, opportunities, VIEW } from './useCrmQueries';
import { useMine } from './useMine';
import { useViewFilter } from '@/hooks/useViewFilter';

const TABS = ['board', 'list', 'calendar'] as const;
type PipelineTab = (typeof TABS)[number];

/** The opportunities that the user sees: on a board by stage, in a list, or by when they close. */
export function usePipelineScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<PipelineTab>('board');
  const [stage, setStage] = useState<string | null>(null);
  const mine = useMine();
  const owner = useViewFilter(t('crm.whose'), mine ? [mine] : []);
  return {
    allowed: can(VIEW),
    tabs: {
      tabs: TABS.map((value) => ({ value, label: t(`crm.pipeline.tabs.${value}`) })),
      value: tab,
      onChange: setTab,
    },
    /** Null for whoever sees only their own anyway. */
    owner: mine ? owner.filter : null,
    filters: owner.filters,
    stage: { value: stage, onChange: setStage },
    /** The board shows a stage's first ones, and the list all of them. */
    showStage: (id: string) => {
      setStage(id);
      setTab('list');
    },
    refresh: () => queryClient.invalidateQueries({ queryKey: opportunities.keys.all }),
    create: can(CREATE)
      ? { label: t('crm.opportunities.new'), onPress: () => router.push(ROUTES.newOpportunity) }
      : null,
  };
}
