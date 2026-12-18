import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, ChoiceSheet, QueryState, ScreenContainer } from '@/components';
import { SentRecordOutcome } from '@/features/approvals';

import { QuotationCard } from '../components/QuotationCard';
import { RevisionView } from '../components/RevisionView';
import { useQuotationScreen } from '../hooks/useQuotationScreen';

/** A quotation: whom it is for, its current revision's bill of quantities and terms, who decides
 * on it, and what may be done with it next. */
export function QuotationScreen() {
  const { t } = useTranslation();
  const { allowed, query, quotation, editing, outcome, types, languages } = useQuotationScreen();
  const title = quotation?.number ?? t('sales.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!quotation) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <QuotationCard quotation={quotation} />
      <RevisionView revision={quotation.revision} editing={editing} />
      <SentRecordOutcome {...outcome} />
      {types && <ChoiceSheet {...types} />}
      <ChoiceSheet {...languages} />
    </ScreenContainer>
  );
}
