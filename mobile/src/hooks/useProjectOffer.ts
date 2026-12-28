import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';

/**
 * "Start its project" from a contract that is signed and running (D-135), for whoever may start
 * one. Shared, as contracts may not reach projects (Rule §7). A contract has one project; the
 * project's form says if it already does, and opens it.
 */
export function useProjectOffer(): (contractId: string) => ActionItem[] {
  const { t } = useTranslation();
  const { can, moduleOn } = usePermissions();
  const offered = moduleOn('projects') && can('projects.create');
  return (contractId) =>
    offered
      ? [
          {
            key: 'project',
            label: t('projects.actions.begin'),
            icon: 'clipboard-flow-outline',
            onPress: () => router.push({ pathname: ROUTES.newProject, params: { contractId } }),
          },
        ]
      : [];
}
