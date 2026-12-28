import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  AppTabs,
  AppText,
  FloatingActionButton,
  QueryState,
  ScreenContainer,
} from '@/components';

import { PlanMilestones } from '../components/PlanMilestones';
import { PlanTimeline } from '../components/PlanTimeline';
import { TaskBoard } from '../components/TaskBoard';
import { TaskList } from '../components/TaskList';
import { usePlanScreen } from '../hooks/usePlanScreen';

/** A project's plan: its tasks in a list, on a board, and over time, and its milestones. */
export function PlanScreen() {
  const { t } = useTranslation();
  const title = t('projects.plans.title');
  const { allowed, query, project, plans, tab, tabs, create, refresh, ...screen } = usePlanScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!project) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  const { id, name } = project;
  return (
    <ScreenContainer
      title={title}
      scroll={tab === 'board' || tab === 'milestones'}
      onRefresh={refresh}
      floating={create && <FloatingActionButton {...create} />}
    >
      <AppText tone="secondary">{name}</AppText>
      <AppTabs {...tabs} />
      {tab === 'list' && <TaskList projectId={id} status={screen.status} />}
      {tab === 'board' && <TaskBoard projectId={id} plans={plans} showStatus={screen.showStatus} />}
      {tab === 'timeline' && <PlanTimeline projectId={id} />}
      {tab === 'milestones' && <PlanMilestones projectId={id} plans={plans} />}
    </ScreenContainer>
  );
}
