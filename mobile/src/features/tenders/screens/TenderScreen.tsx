import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, ActionList, QueryState, ScreenContainer } from '@/components';
import { RecordDocuments } from '@/features/documents';

import { TenderCard } from '../components/TenderCard';
import { TenderDeadlines } from '../components/TenderDeadlines';
import { TenderOffers } from '../components/TenderOffers';
import { TENDER } from '../hooks/useTenderQueries';
import { useTenderScreen } from '../hooks/useTenderScreen';

/** A tender: what it is and for whom, what may be done next, its offers, its deadlines, and the
 * documents that go with it. */
export function TenderScreen() {
  const { t } = useTranslation();
  const { allowed, query, tender, actions, offers, deadlines } = useTenderScreen();
  const title = tender?.number ?? t('tenders.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!tender) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <TenderCard tender={tender} />
      <ActionList title={t('actions.title')} items={actions} />
      <TenderOffers tender={tender} {...offers} />
      <TenderDeadlines {...deadlines} />
      <RecordDocuments
        record={{ type: TENDER, id: tender.id, canChange: tender.can_manage_documents }}
      />
    </ScreenContainer>
  );
}
