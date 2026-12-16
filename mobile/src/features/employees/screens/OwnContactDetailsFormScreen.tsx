import { FormScreen } from '@/components';

import { ContactDetailsFields } from '../components/ContactDetailsFields';
import { useOwnContactDetailsFormScreen } from '../hooks/useOwnContactDetailsFormScreen';

/** The user's own personal email, phone, and address: `/profile/employment/contact-details`. */
export function OwnContactDetailsFormScreen() {
  const { screen, control } = useOwnContactDetailsFormScreen();
  return (
    <FormScreen {...screen}>
      <ContactDetailsFields control={control} />
    </FormScreen>
  );
}
