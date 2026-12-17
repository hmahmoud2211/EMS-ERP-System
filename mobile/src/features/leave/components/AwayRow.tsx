import { useTranslation } from 'react-i18next';

import { LifecycleBadge, ListItem } from '@/components';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';

import type { AwayEntry } from '../api/leaveApi';

export interface AwayRowProps {
  title: string;
  subtitle: string;
  status: AwayEntry['status'];
  onPress?: () => void;
}

/** Somebody who is away, and whether that is still to be decided. */
export function AwayRow({ title, subtitle, status, onPress }: AwayRowProps) {
  const { t } = useTranslation();
  const label = useLifecycleLabel();
  const undecided = status !== 'approved';
  return (
    <ListItem
      title={title}
      subtitle={subtitle}
      person
      trailing={undecided && <LifecycleBadge status={status} />}
      accessibilityLabel={[title, subtitle, undecided && label(status)]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
      onPress={onPress}
    />
  );
}
