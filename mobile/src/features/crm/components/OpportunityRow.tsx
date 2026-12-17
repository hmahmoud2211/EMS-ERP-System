import { useTranslation } from 'react-i18next';

import { ListItem } from '@/components';
import { joinDetails } from '@/localization';

import type { OpportunityText } from '../hooks/useOpportunityRow';
import { StageBadge } from './StageBadge';

export interface OpportunityRowProps {
  item: OpportunityText;
  /** On a customer's own page, which says whose they all are. */
  ofCustomer?: boolean;
}

/** An opportunity in a list: what it is, for whom, what it is worth, and when it closes. */
export function OpportunityRow({ item, ofCustomer = false }: OpportunityRowProps) {
  const { t } = useTranslation();
  const customer = ofCustomer ? null : item.customer;
  return (
    <ListItem
      title={item.title}
      subtitle={joinDetails([customer, item.value]) || undefined}
      meta={item.shortly ?? undefined}
      trailing={<StageBadge stage={item.stage} />}
      accessibilityLabel={[item.title, customer, item.value, item.when, item.stageName]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
      onPress={item.open}
    />
  );
}
