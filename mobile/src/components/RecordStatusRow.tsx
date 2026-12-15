import { useTranslation } from 'react-i18next';

import { DetailRow } from './DetailRow';
import { StatusBadge } from './StatusBadge';

export interface RecordStatusRowProps {
  inactive: boolean;
}

/** A set-up record's status on its detail screen (`RecordStatus`). */
export function RecordStatusRow({ inactive }: RecordStatusRowProps) {
  const { t } = useTranslation();
  return (
    <DetailRow label={t('records.fields.status')}>
      <StatusBadge
        label={t(inactive ? 'records.status.inactive' : 'records.status.active')}
        tone={inactive ? 'neutral' : 'success'}
      />
    </DetailRow>
  );
}
