import { ScreenContainer } from './ScreenContainer';
import { AccessDeniedState } from './states/AccessDeniedState';

export interface AccessDeniedScreenProps {
  /** The screen's title, translated. */
  title: string;
}

/**
 * A pushed screen the user may not open, such as one reached from a link (Rule §19). The API
 * refuses its requests anyway; the screen doesn't send them.
 */
export function AccessDeniedScreen({ title }: AccessDeniedScreenProps) {
  return (
    <ScreenContainer title={title} centered>
      <AccessDeniedState />
    </ScreenContainer>
  );
}
