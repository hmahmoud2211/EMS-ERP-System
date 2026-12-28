import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow } from '@/components';

import type { ProjectRead } from '../api/projectsApi';
import { useProjectText } from '../hooks/useProjectText';

/** Whom a project is for, who runs it and where, its days, and for whoever may see it, what its
 * contract is worth. */
export function ProjectDetails({ project }: { project: ProjectRead }) {
  const { t } = useTranslation();
  const text = useProjectText();
  const { contract, contract_value: value } = project;
  // Only the days that have come.
  const happened = [
    ['projects.fields.startedOn', project.started_on],
    ['projects.fields.completedOn', project.completed_on],
    ['projects.fields.closedOn', project.closed_on],
    ['projects.fields.cancelledOn', project.cancelled_on],
  ] as const;
  return (
    <AppCard title={t('projects.details')}>
      <DetailRow label={t('projects.fields.number')} value={project.number} ltr />
      <DetailRow label={t('projects.fields.customer')} value={text.customer(project.customer)} />
      <DetailRow
        label={t('projects.fields.contract')}
        value={contract ? `${contract.number} · ${contract.title}` : t('projects.noContract')}
      />
      {value && (
        <DetailRow
          label={t('projects.fields.contractValue')}
          value={text.money(value.amount, value.currency)}
        />
      )}
      <DetailRow label={t('projects.fields.category')} value={text.coded(project.category)} />
      <DetailRow label={t('projects.fields.priority')} value={text.priority(project.priority)} />
      <DetailRow label={t('projects.fields.manager')} value={project.manager?.display_name} />
      <DetailRow label={t('projects.fields.department')} value={text.coded(project.department)} />
      <DetailRow label={t('projects.fields.branch')} value={text.coded(project.branch)} />
      <DetailRow label={t('projects.fields.location')} value={project.location} />
      <DetailRow label={t('projects.fields.startsOn')} value={text.day(project.starts_on)} />
      <DetailRow label={t('projects.fields.dueOn')} value={text.day(project.due_on)} />
      {happened.map(([label, day]) =>
        day ? <DetailRow key={label} label={t(label)} value={text.day(day)} /> : null,
      )}
    </AppCard>
  );
}
