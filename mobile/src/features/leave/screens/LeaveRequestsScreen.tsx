import { useTranslation } from 'react-i18next';

import { SentRecordList } from '@/features/approvals';

import type { LeaveRequestItem } from '../api/leaveApi';
import { useLeaveRequestsScreen } from '../hooks/useLeaveRequestsScreen';

/** The leave one asked for, and that of the employees one may see. */
export function LeaveRequestsScreen() {
  const { t } = useTranslation();
  return (
    <SentRecordList<LeaveRequestItem>
      {...useLeaveRequestsScreen()}
      title={t('leave.requests.title')}
      empty={{ title: t('leave.requests.empty'), icon: 'beach' }}
    />
  );
}
