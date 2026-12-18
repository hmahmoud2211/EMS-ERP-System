import { useTranslation } from 'react-i18next';

import { LifecycleBadge, ListItem } from '@/components';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';

import type { QuotationRowText } from '../hooks/useQuotationsScreen';

/** A quotation in a list: its title, number, and customer, then what it comes to and where it
 * stands. */
export function QuotationRow({ status, ...row }: QuotationRowText) {
  const { t } = useTranslation();
  const label = useLifecycleLabel();
  return (
    <ListItem
      {...row}
      icon="file-document-outline"
      trailing={<LifecycleBadge status={status} />}
      accessibilityLabel={[row.title, row.subtitle, row.meta, label(status)]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
    />
  );
}
