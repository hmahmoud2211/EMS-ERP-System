import { FormScreen } from '@/components';

import { StepFields } from '../components/StepFields';
import { useTaskStepScreen } from '../hooks/useTaskStepScreen';

/** The day a task was started or done, what is in its way, or why it is cancelled: the route's
 * `step` says which. */
export function TaskStepScreen() {
  const { screen, fields } = useTaskStepScreen();
  return (
    <FormScreen {...screen}>
      <StepFields {...fields} />
    </FormScreen>
  );
}
