import { useMutation, useQueryClient } from '@tanstack/react-query';

import { type Bootstrap, isApiError, meApi, type MeUpdate } from '@/api';

import { bootstrapKeys, useBootstrapQuery } from './useBootstrapQuery';

export type MeChanges = Omit<MeUpdate, 'version'>;

/**
 * Changes the user's phone or preferences. The answer replaces the account in the bootstrap at
 * once, so the next change carries the new version; a version conflict reloads it.
 */
export function useUpdateMeMutation() {
  const queryClient = useQueryClient();
  const version = useBootstrapQuery().data?.user.version;
  return useMutation({
    mutationFn: (changes: MeChanges) => {
      if (version === undefined) throw new Error('The account is not loaded.');
      return meApi.update({ ...changes, version });
    },
    onSuccess: (user) => {
      queryClient.setQueriesData<Bootstrap>({ queryKey: bootstrapKeys.all }, (old) =>
        old ? { ...old, user: { ...old.user, ...user } } : old,
      );
    },
    onError: (error) => {
      if (isApiError(error) && error.code === 'version_conflict') {
        void queryClient.invalidateQueries({ queryKey: bootstrapKeys.all });
      }
    },
  });
}
