import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, ChoiceSheet, QueryState, ScreenContainer } from '@/components';
import { SentRecordOutcome } from '@/features/approvals';

import { VariationCard } from '../components/VariationCard';
import { useVariationScreen } from '../hooks/useVariationScreen';

/** A variation order: what it changes in its contract, who decides on it internally, and what
 * may be done with it next, such as writing down the customer's answer. */
export function VariationScreen() {
  const { t } = useTranslation();
  const { allowed, query, variation, outcome, types } = useVariationScreen();
  const title = variation?.number ?? t('contracts.variations.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!variation) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <VariationCard variation={variation} />
      <SentRecordOutcome {...outcome} />
      {types && <ChoiceSheet {...types} />}
    </ScreenContainer>
  );
}
