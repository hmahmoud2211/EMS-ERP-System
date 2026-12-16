import { FormScreen } from '@/components';

import { EmergencyContactFields } from '../components/EmergencyContactFields';
import { useOwnEmergencyContactFormScreen } from '../hooks/useEmergencyContactFormScreens';

/** The user's own new emergency contact, or one of them: the route says which. */
export function OwnEmergencyContactFormScreen() {
  const { screen, control } = useOwnEmergencyContactFormScreen();
  return (
    <FormScreen {...screen}>
      <EmergencyContactFields control={control} />
    </FormScreen>
  );
}
