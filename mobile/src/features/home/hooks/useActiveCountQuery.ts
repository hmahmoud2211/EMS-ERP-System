import { useQuery } from '@tanstack/react-query';

import { type CountedResource, homeApi } from '../api/homeApi';

export const homeKeys = {
  activeCount: (resource: CountedResource) => ['home', 'active-count', resource] as const,
};

/** An active-record count, asked for only when the user may see the list (`enabled`). */
export function useActiveCountQuery(resource: CountedResource, enabled: boolean) {
  return useQuery({
    queryKey: homeKeys.activeCount(resource),
    queryFn: ({ signal }) => homeApi.activeCount(resource, signal),
    enabled,
  });
}
