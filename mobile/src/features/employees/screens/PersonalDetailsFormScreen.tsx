import { FormScreen } from '@/components';

import { PersonalDetailsFields } from '../components/PersonalDetailsFields';
import { usePersonalDetailsFormScreen } from '../hooks/usePersonalDetailsFormScreen';

/** An employee's restricted details: `/employees/[employeeId]/personal-details`. */
export function PersonalDetailsFormScreen() {
  const { screen, ...fields } = usePersonalDetailsFormScreen();
  return (
    <FormScreen {...screen}>
      <PersonalDetailsFields {...fields} />
    </FormScreen>
  );
}
