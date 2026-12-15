import { useTranslation } from 'react-i18next';

import { DetailRow, StatusBadge } from '@/components';

export interface RecordStatusRowProps {
  inactive: boolean;
}

/** A structure record's status on its detail screen (`RecordStatus`). */
export function RecordStatusRow({ inactive }: RecordStatusRowProps) {
  const { t } = useTranslation();
  return (
    <DetailRow label={t('organizations.fields.status')}>
      <StatusBadge
        label={t(inactive ? 'organizations.status.inactive' : 'organizations.status.active')}
        tone={inactive ? 'neutral' : 'success'}
      />
    </DetailRow>
  );
}
