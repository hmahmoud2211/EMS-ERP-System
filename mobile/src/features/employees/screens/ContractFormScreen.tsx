import { FormScreen } from '@/components';

import { ContractFields } from '../components/ContractFields';
import { useContractFormScreen } from '../hooks/useContractFormScreen';

/** A new contract, or one: the route says which (`contracts/new` or `/[contractId]`). */
export function ContractFormScreen() {
  const { screen, ...fields } = useContractFormScreen();
  return (
    <FormScreen {...screen}>
      <ContractFields {...fields} />
    </FormScreen>
  );
}
