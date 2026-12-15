import { useTranslation } from 'react-i18next';

import { ListItem } from './ListItem';
import { StatusBadge } from './StatusBadge';

export interface RecordRowProps {
  title: string;
  /** The code and details, joined with " · ". */
  subtitle: string;
  inactive: boolean;
  /** Opens the record, for whoever may. */
  open?: () => void;
}

/** A set-up record in a list (`useRecordList`): its name, code and details, and "Inactive". */
export function RecordRow({ title, subtitle, inactive, open }: RecordRowProps) {
  const { t } = useTranslation();
  const status = t('records.status.inactive');
  return (
    <ListItem
      title={title}
      subtitle={subtitle}
      trailing={inactive && <StatusBadge label={status} tone="neutral" />}
      accessibilityLabel={[title, subtitle, inactive && status].filter(Boolean).join(', ')}
      onPress={open}
    />
  );
}
