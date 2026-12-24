import { ContactFields, FormScreen } from '@/components';

import { useContactFormScreen } from '../hooks/useContactFormScreen';

/** Somebody to talk to at a customer: the route says which, or a new one. */
export function ContactFormScreen() {
  const { screen, control, editing } = useContactFormScreen();
  return (
    <FormScreen {...screen}>
      <ContactFields control={control} editing={editing} />
    </FormScreen>
  );
}
