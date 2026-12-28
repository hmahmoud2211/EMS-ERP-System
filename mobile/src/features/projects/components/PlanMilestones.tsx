import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem, QueryState, RelatedGroup } from '@/components';

import { useMilestoneList } from '../hooks/useMilestoneList';

export interface PlanMilestonesProps {
  projectId: string;
  plans: boolean;
}

/** A project's milestones by the day they are due, and what its contract bills beside them. */
export function PlanMilestones({ projectId, plans }: PlanMilestonesProps) {
  const { t } = useTranslation();
  const { query, list, milestone, payments, payment } = useMilestoneList(projectId, plans);
  if (!query.data) return <QueryState query={query} />;
  return (
    <>
      <RelatedGroup
        title={t('projects.milestones.title')}
        query={list}
        empty={t('projects.milestones.empty')}
        renderItem={(item) => <ListItem {...milestone(item)} />}
      />
      <ListGroup title={t('projects.milestones.payments')}>
        {payments.map((item) => (
          <ListItem key={item.id} {...payment(item)} icon="cash-multiple" />
        ))}
      </ListGroup>
    </>
  );
}
