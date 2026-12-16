import { FormScreen } from '@/components';

import { EmployeeFields } from '../components/EmployeeFields';
import { useEmployeeFormScreen } from '../hooks/useEmployeeFormScreen';

/** A new employee record, or one's details: `/employees/new` or `/[employeeId]/edit`. */
export function EmployeeFormScreen() {
  const { screen, fields } = useEmployeeFormScreen();
  return (
    <FormScreen {...screen}>
      <EmployeeFields {...fields} />
    </FormScreen>
  );
}
