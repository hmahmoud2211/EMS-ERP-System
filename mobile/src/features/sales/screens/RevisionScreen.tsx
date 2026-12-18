import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppCard,
  ChoiceSheet,
  DetailRow,
  LifecycleBadge,
  QueryState,
  ScreenContainer,
} from '@/components';

import { RevisionView } from '../components/RevisionView';
import { useRevisionScreen } from '../hooks/useRevisionScreen';
import { useSalesText } from '../hooks/useSalesText';

/** One revision of a quotation as it was kept, its bill and terms read-only. */
export function RevisionScreen() {
  const { t } = useTranslation();
  const text = useSalesText();
  const { allowed, query, revision, title, actions, languages } = useRevisionScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!revision) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <AppCard title={revision.title}>
        <LifecycleBadge status={revision.status} />
        <DetailRow label={t('sales.fields.validUntil')} value={text.day(revision.valid_until)} />
        <DetailRow label={t('sales.fields.contact')} value={revision.contact?.name} />
        <DetailRow label={t('sales.revisions.by')} value={revision.created_by?.display_name} />
      </AppCard>
      <RevisionView revision={revision} editing={null} />
      <ActionList title={t('actions.title')} items={actions} />
      <ChoiceSheet {...languages} />
    </ScreenContainer>
  );
}
