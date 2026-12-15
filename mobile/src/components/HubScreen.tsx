import { AccessDeniedScreen } from './AccessDeniedScreen';
import type { AppIconName } from './AppIcon';
import { AppText } from './AppText';
import { ListGroup } from './ListGroup';
import { ListItem } from './ListItem';
import { ScreenContainer } from './ScreenContainer';

export interface HubSection {
  key: string;
  /** Translated. */
  title: string;
  /** Translated: the heading of the sections around it, in a longer hub. */
  group?: string;
  icon: AppIconName;
  onPress: () => void;
}

export interface HubScreenProps {
  /** Translated, such as the module's title. */
  title: string;
  /** Translated: what the sections hold. */
  intro: string;
  /** Whether the user may open any section; the sections are only those they may. */
  allowed: boolean;
  sections: readonly HubSection[];
}

/** A module's home that lists its sections, such as the audit trail's (DESIGN_SYSTEM §9). */
export function HubScreen({ title, intro, allowed, sections }: HubScreenProps) {
  if (!allowed) return <AccessDeniedScreen title={title} />;
  const groups = [...new Set(sections.map((section) => section.group))];
  return (
    <ScreenContainer scroll title={title}>
      <AppText tone="secondary">{intro}</AppText>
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
    </ScreenContainer>
  );
}
