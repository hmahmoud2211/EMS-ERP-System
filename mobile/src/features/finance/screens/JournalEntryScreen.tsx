import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppCard,
  DetailRow,
  LifecycleBadge,
  ListGroup,
  ListItem,
  NoticeCard,
  QueryState,
  ScreenContainer,
} from '@/components';

import { EntryTotals } from '../components/EntryTotals';
import { LineAmount } from '../components/LineAmount';
import { useJournalEntryScreen } from '../hooks/useJournalEntryScreen';

/** One journal entry: who prepared and posted it, its lines, and their totals. */
export function JournalEntryScreen() {
  const { t } = useTranslation();
  const { title, allowed, query, entry, mustBeOther, actions } = useJournalEntryScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!entry) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      {mustBeOther && (
        <NoticeCard
          title={t('finance.entries.otherTitle')}
          message={t('finance.entries.otherMessage')}
        />
      )}
      <AppCard>
        <DetailRow label={t('records.fields.status')}>
          <LifecycleBadge status={entry.status} />
        </DetailRow>
        {entry.rows.map((row) => (
          <DetailRow key={row.label} {...row} />
        ))}
      </AppCard>
      <ListGroup title={t('finance.entries.lines.title')}>
        {entry.lines.map(({ key, side, amount, ...line }) => (
          <ListItem key={key} {...line} trailing={<LineAmount side={side} amount={amount} />} />
        ))}
      </ListGroup>
      <EntryTotals totals={entry.totals} />
      <ActionList title={t('actions.title')} items={actions} />
    </ScreenContainer>
  );
}
