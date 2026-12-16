import type { AppIconName } from './AppIcon';
import { ListGroup } from './ListGroup';
import { ListItem } from './ListItem';

export interface HubSection {
  key: string;
  /** Translated. */
  title: string;
  /** Translated: the heading of the sections around it, in a longer hub. */
  group?: string;
  icon: AppIconName;
  onPress: () => void;
}

export interface HubSectionsProps {
  /** Only those the user may open (`useHubSections`). */
  sections: readonly HubSection[];
}

/** The sections of a module's home, under their headings. `HubScreen` is the whole screen. */
export function HubSections({ sections }: HubSectionsProps) {
  const groups = [...new Set(sections.map((section) => section.group))];
  return (
    <>
      {groups.map((group) => (
        <ListGroup key={group ?? ''} title={group}>
          {sections
            .filter((section) => section.group === group)
            .map((section) => (
              <ListItem
                key={section.key}
                title={section.title}
                icon={section.icon}
                onPress={section.onPress}
              />
            ))}
        </ListGroup>
      ))}
    </>
  );
}
