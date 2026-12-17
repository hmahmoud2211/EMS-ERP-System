import type { AppIconName } from './AppIcon';
import { ListGroup } from './ListGroup';
import { ListItem } from './ListItem';

export interface ActionItem {
  key: string;
  /** A translated verb, such as "Suspend". */
  label: string;
  icon: AppIconName;
  /** Takes something away, such as "Delete" or "Suspend": in red, and it goes last. */
  destructive?: boolean;
  onPress: () => void;
}

export interface ActionListProps {
  /** Translated, such as "Actions". */
  title: string;
  /** Only the actions the user may take on this record; an empty list shows nothing. */
  items: readonly ActionItem[];
}

/** A record's actions as a group of rows (DESIGN_SYSTEM §9), each opening its own confirmation. */
export function ActionList({ title, items }: ActionListProps) {
  if (items.length === 0) return null;
  return (
    <ListGroup title={title}>
      {items.map((item) => (
        <ListItem
          key={item.key}
          title={item.label}
          icon={item.icon}
          tone={item.destructive ? 'danger' : undefined}
          onPress={item.onPress}
        />
      ))}
    </ListGroup>
  );
}
