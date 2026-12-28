import { useTranslation } from 'react-i18next';

import { AppCard, AppText, LifecycleBadge, MeterBar, StatusBadge } from '@/components';

import type { ProjectRead } from '../api/projectsApi';
import { useProjectText } from '../hooks/useProjectText';

/** What a project is, where it stands, and how much of its tasks is done. */
export function ProjectCard({ project }: { project: ProjectRead }) {
  const { t } = useTranslation();
  const text = useProjectText();
  const percent = project.completion_percent;
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {project.name}
      </AppText>
      <LifecycleBadge status={project.status} />
      {project.overdue && (
        <StatusBadge
          tone="danger"
          icon="alert-circle-outline"
          label={t('projects.list.late', { day: text.day(project.due_on) ?? '' })}
        />
      )}
      <AppText variant="subtitle">
        {t('projects.list.progress', { percent: text.percent(percent) })}
      </AppText>
      <MeterBar share={percent / 100} />
      <AppText variant="caption" tone="secondary">
        {t('projects.progressHelper')}
      </AppText>
      {project.status_reason ? (
        <AppText>{t('projects.reason', { reason: project.status_reason })}</AppText>
      ) : null}
      {project.description ? <AppText>{project.description}</AppText> : null}
    </AppCard>
  );
}
