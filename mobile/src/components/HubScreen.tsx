import { AccessDeniedScreen } from './AccessDeniedScreen';
import { AppText } from './AppText';
import { type HubSection, HubSections } from './HubSections';
import { ScreenContainer } from './ScreenContainer';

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
  return (
    <ScreenContainer scroll title={title}>
      <AppText tone="secondary">{intro}</AppText>
      <HubSections sections={sections} />
    </ScreenContainer>
  );
}
