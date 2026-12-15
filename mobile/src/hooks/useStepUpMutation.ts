import { type QueryKey, useMutation, useQueryClient } from '@tanstack/react-query';

import { type ActionHeaders, useActionKey } from './useActionKey';
import { useStepUp } from './useStepUp';

/**
 * A change (SECURITY §3.7): sent through step-up, so an action the API keeps behind a recent
 * sign-in asks for one, and with the headers that stop a repeat from running twice
 * (`useActionKey`), which a `POST` should pass on. Afterwards, worked or failed, the queries it
 * touches refresh, so a version conflict shows the newer record.
 */
export function useStepUpMutation<Variables, Result>(
  send: (variables: Variables, headers: ActionHeaders) => Promise<Result>,
  refresh: readonly QueryKey[],
) {
  const stepUp = useStepUp();
  const queryClient = useQueryClient();
  const action = useActionKey();
  return useMutation({
    mutationFn: (variables: Variables) => {
      const headers = action.headersFor(variables);
      return stepUp.run(() => send(variables, headers));
    },
    onSuccess: action.done,
    onSettled: () =>
      Promise.all(refresh.map((queryKey) => queryClient.invalidateQueries({ queryKey }))),
  });
}
