import { FormScreen } from '@/components';

import { EmergencyContactFields } from '../components/EmergencyContactFields';
import { useEmergencyContactFormScreen } from '../hooks/useEmergencyContactFormScreens';

/** An employee's new emergency contact, or one of them: the route says which. */
export function EmergencyContactFormScreen() {
  const { screen, control } = useEmergencyContactFormScreen();
  return (
    <FormScreen {...screen}>
      <EmergencyContactFields control={control} />
    </FormScreen>
  );
}
