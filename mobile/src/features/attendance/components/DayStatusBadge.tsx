import { useTranslation } from 'react-i18next';

import { StatusBadge } from '@/components';

import { DAY_LOOKS, type DayStatus } from '../constants/looks';

/** Where a day stands, such as "Present" or "Not recorded". */
export function DayStatusBadge({ status }: { status: DayStatus }) {
  const { t } = useTranslation();
  const { tone, icon } = DAY_LOOKS[status];
  return <StatusBadge label={t(`attendance.status.${status}`)} tone={tone} icon={icon} />;
}
