import { useTranslation } from 'react-i18next';

import { LifecycleBadge, ListItem } from '@/components';
import type { LifecycleStatus } from '@/constants/lifecycle';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';

export interface AnnouncementRowProps {
  title: string;
  subtitle: string;
  /** Where it stands, for whoever writes them. */
  status: LifecycleStatus | null;
  onPress: () => void;
}

/** An announcement in a list. */
export function AnnouncementRow({ title, subtitle, status, onPress }: AnnouncementRowProps) {
  const { t } = useTranslation();
  const label = useLifecycleLabel();
  return (
    <ListItem
      title={title}
      subtitle={subtitle}
      icon="bullhorn-outline"
      trailing={status && <LifecycleBadge status={status} />}
      accessibilityLabel={[title, subtitle, status && label(status)]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
      onPress={onPress}
    />
  );
}
