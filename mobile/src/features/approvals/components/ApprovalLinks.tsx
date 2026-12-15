import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useHubSections } from '@/hooks/useHubSections';

/** From the inbox: who decides while the user is away, and the tasks nobody has. */
export function ApprovalLinks() {
  const { t } = useTranslation();
  const { sections } = useHubSections([
    {
      key: 'delegations',
      title: 'approvals.delegations.title',
      route: ROUTES.delegations,
      icon: 'account-switch-outline',
      permissions: ['approvals.tasks.act'],
    },
    {
      key: 'unassigned',
      title: 'approvals.unassigned.title',
      route: ROUTES.unassignedTasks,
      icon: 'account-question-outline',
      permissions: ['approvals.workflows.manage'],
    },
  ]);
  return (
    <ListGroup title={t('approvals.manage')}>
      {sections.map((section) => (
        <ListItem
          key={section.key}
          title={section.title}
          icon={section.icon}
          onPress={section.onPress}
        />
      ))}
    </ListGroup>
  );
}
