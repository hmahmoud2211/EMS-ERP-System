import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem } from '@/components';
import { useReminderLabel } from '@/features/calendar';

import type { DeadlineRead } from '../api/tendersApi';
import { DEADLINE_LOOKS } from '../constants/tenderLooks';
import { useTenderText } from '../hooks/useTenderText';

export interface TenderDeadlinesProps {
  deadlines: DeadlineRead[];
  /** What a press opens, while the deadlines may change: null keeps them as they are. */
  editing: { onDeadline: (deadlineId: string) => void; onAdd: () => void } | null;
}

/** The dates a tender is held to, the soonest first, each with its reminder. */
export function TenderDeadlines({ deadlines, editing }: TenderDeadlinesProps) {
  const { t } = useTranslation();
  const text = useTenderText();
  const reminder = useReminderLabel();
  return (
    <ListGroup title={t('tenders.deadlines.title')}>
      {deadlines.map((deadline) => (
        <ListItem
          key={deadline.id}
          title={text.deadline(deadline)}
          subtitle={text.time(deadline.due_at) ?? undefined}
          meta={reminder(deadline.remind_minutes_before)}
          icon={DEADLINE_LOOKS[deadline.kind].icon}
          onPress={editing ? () => editing.onDeadline(deadline.id) : undefined}
        />
      ))}
      {editing && (
        <ListItem title={t('tenders.deadlines.new')} icon="plus" onPress={editing.onAdd} />
      )}
    </ListGroup>
  );
}
