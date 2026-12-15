import { useTranslation } from 'react-i18next';

import { ListItem, StatusBadge } from '@/components';

import type { StructureRowText } from '../hooks/useStructureList';

export interface StructureRowProps extends StructureRowText {
  open?: () => void;
}

/** A structure record in a list: its name, code and details, and "Inactive" when it is. */
export function StructureRow({ title, subtitle, inactive, open }: StructureRowProps) {
  const { t } = useTranslation();
  const status = t('organizations.status.inactive');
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
