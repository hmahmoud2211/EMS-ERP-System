import { useTranslation } from 'react-i18next';

import type { AppIconName } from './AppIcon';
import { ListItem } from './ListItem';
import { StatusBadge } from './StatusBadge';

export interface RecordRowProps {
  title: string;
  /** The code and details, joined with " · ". */
  subtitle: string;
  inactive: boolean;
  /** Opens the record, for whoever may. */
  open?: () => void;
  /** Its list's icon, unless what stands beside it takes its place. */
  icon?: AppIconName | null;
}

/** A set-up record in a list (`useRecordList`): its name, code and details, and "Inactive". */
export function RecordRow({ title, subtitle, inactive, open, icon }: RecordRowProps) {
  const { t } = useTranslation();
  const status = t('records.status.inactive');
  return (
    <ListItem
      title={title}
      icon={icon}
      subtitle={subtitle}
      trailing={inactive && <StatusBadge label={status} tone="neutral" />}
      accessibilityLabel={[title, subtitle, inactive && status].filter(Boolean).join(', ')}
      onPress={open}
    />
  );
}
