import { useTranslation } from 'react-i18next';

import { ListItem, StatusBadge } from '@/components';

import type { SupplierResponse } from '../api/purchasingApi';
import { RESPONSE_LOOKS } from '../constants/procurement';

export interface AskedSupplierRowProps {
  title: string;
  subtitle?: string;
  /** What a supplier that won't quote said. */
  meta?: string;
  response: SupplierResponse;
  onPress?: () => void;
}

/** A supplier that is asked to quote, and whether it did. */
export function AskedSupplierRow({ response, ...row }: AskedSupplierRowProps) {
  const { t } = useTranslation();
  const label = t(`procurement.rfqs.responses.${response}`);
  return (
    <ListItem
      {...row}
      trailing={<StatusBadge label={label} {...RESPONSE_LOOKS[response]} />}
      accessibilityLabel={[row.title, row.subtitle, row.meta, label]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
    />
  );
}
