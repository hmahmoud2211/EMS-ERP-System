import { useTranslation } from 'react-i18next';

import { AppText, DataList, ListGroup, ListItem } from '@/components';

import { useTimeline } from '../hooks/useTimeline';
import { TimelineBarRow } from './TimelineBarRow';

/** A project's plan as bars over time, one level at a time: its parts, tasks, and milestones. */
export function PlanTimeline({ projectId }: { projectId: string }) {
  const { t } = useTranslation();
  const { query, row, whole, part } = useTimeline(projectId);
  return (
    <DataList
      query={query}
      header={
        <>
          {part && (
            <ListGroup>
              <ListItem
                title={part.name}
                subtitle={t('projects.timeline.up')}
                icon="arrow-up"
                onPress={part.onBack}
              />
            </ListGroup>
          )}
          {whole && (
            <AppText variant="caption" tone="secondary">
              {t('projects.timeline.about', { days: whole })}
            </AppText>
          )}
        </>
      }
      keyExtractor={(item) => item.id}
      renderItem={(item) => <TimelineBarRow {...row(item)} />}
      empty={{ title: t('projects.timeline.empty'), icon: 'chart-gantt' }}
      twoLine
    />
  );
}
