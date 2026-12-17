import { useTranslation } from 'react-i18next';

import { ListItem } from '@/components';

import type { OpportunityText } from '../hooks/useOpportunityRow';
import { StageBadge } from './StageBadge';

/** An opportunity in a list: what it is, for whom, what it is worth, and when it closes. */
export function OpportunityRow({ item }: { item: OpportunityText }) {
  const { t } = useTranslation();
  return (
    <ListItem
      title={item.title}
      subtitle={item.customer}
      meta={item.details || undefined}
      trailing={<StageBadge stage={item.stage} />}
      accessibilityLabel={[item.title, item.customer, item.details, item.stageName]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
      onPress={item.open}
    />
  );
}
