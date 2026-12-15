import {
  apiClient,
  listRequest,
  type ListResponse,
  type PageRequest,
  resourceApi,
  type Schema,
} from '@/api';

export type PermissionRead = Schema<'PermissionRead'>;
export type RoleListItem = Schema<'RoleListItem'>;
export type RoleRead = Schema<'RoleRead'>;
export type RoleGrant = Schema<'RoleGrant'>;
export type DataScope = Schema<'DataScope'>;
export type AssignmentRead = Schema<'AssignmentRead'>;
export type AssignmentCreate = Schema<'AssignmentCreate'>;
export type AssignmentScope = Schema<'AssignmentScope'>;

/** Roles: the built-in ones, the group's templates, and the active organization's own. */
export const rolesApi = resourceApi<
  RoleListItem,
  RoleRead,
  Schema<'RoleCreate'>,
  Schema<'RoleUpdate'>
>('/roles', 'code');

/**
 * The permission catalogue and role assignments (PERMISSIONS §5–§7). Granting and removing a
 * role need a recent sign-in; the feature's hooks run them through step-up (Rule §8).
 */
export const accessApi = {
  /** The whole catalogue, page by page: the permission editor shows all of it. */
  async permissions(signal?: AbortSignal): Promise<PermissionRead[]> {
    const all: PermissionRead[] = [];
    let cursor: string | undefined;
    do {
      const params = { limit: 100, sort: 'code', cursor };
      const { data } = await apiClient.get<ListResponse<PermissionRead>>('/permissions', {
        params,
        signal,
      });
      all.push(...data.items);
      cursor = data.page.has_more ? (data.page.next_cursor ?? undefined) : undefined;
    } while (cursor);
    return all;
  },
  /** One account's live assignments here, newest first. */
  async assignments(userId: string, request: PageRequest): Promise<ListResponse<AssignmentRead>> {
    const filters = { user_id: userId, revoked_at__isnull: true, sort: '-created_at' };
    const config = listRequest('', request, filters);
    const { data } = await apiClient.get<ListResponse<AssignmentRead>>('/role-assignments', config);
    return data;
  },
  async assign(body: AssignmentCreate): Promise<AssignmentRead> {
    const { data } = await apiClient.post<AssignmentRead>('/role-assignments', body);
    return data;
  },
  async revoke(id: string): Promise<void> {
    await apiClient.post(`/role-assignments/${encodeURIComponent(id)}/actions/revoke`);
  },
};
