import { useTranslation } from 'react-i18next';

import { StatusBadge } from '@/components';

import type { SerialStatus } from '../api/stockApi';
import { SERIAL_TONES } from '../constants/stock';

/** Where an item with a serial number stands: in stock, issued, or scrapped. */
export function SerialStatusBadge({ status }: { status: SerialStatus }) {
  const { t } = useTranslation();
  return (
    <StatusBadge label={t(`inventory.serials.status.${status}`)} tone={SERIAL_TONES[status]} />
  );
}
