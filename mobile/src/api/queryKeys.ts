/**
 * Query keys for one resource (ARCHITECTURE §5): `all` covers everything about it, so a mutation
 * can invalidate the lists, one record, or both. Signing out and switching organization clear
 * the whole cache (P1-20), so keys don't carry the organization.
 */
export function createQueryKeys<const Resource extends string>(resource: Resource) {
  const all = [resource] as const;
  return {
    all,
    lists: () => [...all, 'list'] as const,
    list: <Params extends object>(params: Params) => [...all, 'list', params] as const,
    details: () => [...all, 'detail'] as const,
    detail: (id: string) => [...all, 'detail', id] as const,
  };
}
