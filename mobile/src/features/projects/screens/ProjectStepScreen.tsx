import { FormScreen } from '@/components';

import { StepFields } from '../components/StepFields';
import { useProjectStepScreen } from '../hooks/useProjectStepScreen';

/** The day a project started, was completed, closed, or cancelled, or why it is held: the
 * route's `step` says which. */
export function ProjectStepScreen() {
  const { screen, fields } = useProjectStepScreen();
  return (
    <FormScreen {...screen}>
      <StepFields {...fields} />
    </FormScreen>
  );
}
