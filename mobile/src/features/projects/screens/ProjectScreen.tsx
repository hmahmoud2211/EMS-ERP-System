import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, ActionList, QueryState, ScreenContainer } from '@/components';
import { RecordDocuments } from '@/features/documents';

import { PlanLinks } from '../components/PlanLinks';
import { ProjectCard } from '../components/ProjectCard';
import { ProjectDetails } from '../components/ProjectDetails';
import { ProjectMembers } from '../components/ProjectMembers';
import { PROJECT } from '../hooks/useProjectQueries';
import { useProjectScreen } from '../hooks/useProjectScreen';

/** A project: where it stands, whom it is for, who works on it, what may be done next, and its
 * documents. */
export function ProjectScreen() {
  const { t } = useTranslation();
  const { allowed, query, project, members, actions } = useProjectScreen();
  const title = project?.number ?? t('projects.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!project) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <ProjectCard project={project} />
      <ActionList title={t('actions.title')} items={actions} />
      <ProjectDetails project={project} />
      <PlanLinks projectId={project.id} />
      <ProjectMembers {...members} />
      <RecordDocuments record={{ type: PROJECT, id: project.id, canChange: project.can_update }} />
    </ScreenContainer>
  );
}
