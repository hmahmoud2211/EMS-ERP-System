import { useTranslation } from 'react-i18next';

import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';

import { LifecycleBadge } from './LifecycleBadge';
import { ListGroup } from './ListGroup';
import { ListItem } from './ListItem';

export interface VersionListProps {
  /** From `useRecordVersions`, the latest first. */
  versions: readonly {
    key: string;
    title: string;
    detail?: string;
    status: string;
    open: () => void;
  }[];
}

/** What was published and when, and the draft if there is one. */
export function VersionList({ versions }: VersionListProps) {
  const { t } = useTranslation();
  const label = useLifecycleLabel();
  return (
    <ListGroup title={t('versions.title')}>
      {versions.map(({ key, title, detail, status, open }) => (
        <ListItem
          key={key}
          title={title}
          subtitle={detail}
          trailing={<LifecycleBadge status={status} />}
          accessibilityLabel={[title, detail, label(status)].filter(Boolean).join(', ')}
          onPress={open}
        />
      ))}
    </ListGroup>
  );
}
