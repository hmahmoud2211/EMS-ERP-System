import { type QueryKey, useMutation, useQueryClient } from '@tanstack/react-query';

import { useStepUp } from './useStepUp';

/**
 * An administrator's change (SECURITY §3.7): sent through step-up, so an action the API keeps
 * behind a recent sign-in asks for one. Afterwards, worked or failed, the queries it touches
 * refresh, so a version conflict shows the newer record.
 */
export function useStepUpMutation<Variables, Result>(
  send: (variables: Variables) => Promise<Result>,
  refresh: readonly QueryKey[],
) {
  const stepUp = useStepUp();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (variables: Variables) => stepUp.run(() => send(variables)),
    onSettled: () =>
      Promise.all(refresh.map((queryKey) => queryClient.invalidateQueries({ queryKey }))),
  });
}
