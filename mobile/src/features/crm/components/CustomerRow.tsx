import { useTranslation } from 'react-i18next';

import { ListItem, StatusBadge } from '@/components';

import type { CustomerRowText } from '../hooks/useCustomersScreen';

/** A customer in a list: its name, number, and segment, then where it is and who looks after it. */
export function CustomerRow({ kind, inactive, ...row }: CustomerRowText) {
  const { t } = useTranslation();
  const status = t('records.status.inactive');
  return (
    <ListItem
      {...row}
      icon={kind === 'company' ? 'domain' : 'account-outline'}
      trailing={inactive && <StatusBadge label={status} tone="neutral" />}
      accessibilityLabel={[row.title, row.subtitle, row.meta, inactive && status]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
    />
  );
}
