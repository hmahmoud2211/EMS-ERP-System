import { BankDetailsFields, FormScreen } from '@/components';

import { useBankAccountFormScreen } from '../hooks/useBankAccountFormScreen';

/** A new bank account, or one without its number, which never changes: the route says which. */
export function BankAccountFormScreen() {
  const { screen, control, editing } = useBankAccountFormScreen();
  return (
    <FormScreen {...screen}>
      <BankDetailsFields control={control} editing={editing} />
    </FormScreen>
  );
}
