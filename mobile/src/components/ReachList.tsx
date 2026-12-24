import { useTranslation } from 'react-i18next';

import { type Reachable, useReach } from '@/hooks/useReach';
import { isolateLtr } from '@/localization';

import { ListGroup } from './ListGroup';
import { ListItem } from './ListItem';

export interface ReachListProps {
  /** Whose numbers and addresses; without any, nothing shows. */
  who: Reachable;
  /** Translated. */
  title?: string;
}

/** The numbers and addresses of a customer, a supplier, a lead, or a contact: a tap calls or writes. */
export function ReachList({ who, title }: ReachListProps) {
  const { t } = useTranslation();
  return (
    <ListGroup title={title}>
      {useReach(who).map(({ key, label, value, icon, open }) => (
        <ListItem
          key={key}
          title={label}
          subtitle={isolateLtr(value)}
          icon={icon}
          onPress={open}
          accessibilityLabel={[label, value].join(t('app.listSeparator'))}
        />
      ))}
    </ListGroup>
  );
}
