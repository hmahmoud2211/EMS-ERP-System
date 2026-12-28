import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem } from '@/components';
import { ROUTES } from '@/config/routes';

/** From a project's page to its plan: the tasks, the timeline, and the milestones, and the parts
 * of its work. */
export function PlanLinks({ projectId }: { projectId: string }) {
  const { t } = useTranslation();
  const params = { projectId };
  return (
    <ListGroup title={t('projects.plans.title')}>
      <ListItem
        title={t('projects.plans.open')}
        icon="clipboard-check-outline"
        onPress={() => router.push({ pathname: ROUTES.projectPlan, params })}
      />
      <ListItem
        title={t('projects.structure.title')}
        icon="file-tree-outline"
        onPress={() => router.push({ pathname: ROUTES.projectStructure, params })}
      />
    </ListGroup>
  );
}
