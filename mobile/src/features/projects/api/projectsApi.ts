import { apiClient, resourceApi, type Schema } from '@/api';

export type ProjectListItem = Schema<'ProjectListItem'>;
export type ProjectRead = Schema<'ProjectRead'>;
export type ProjectCreate = Schema<'ProjectCreate'>;
export type ProjectUpdate = Schema<'ProjectUpdate'>;
export type ProjectStatus = Schema<'ProjectStatus'>;
export type ProjectPriority = Schema<'ProjectPriority'>;
export type MemberRead = Schema<'ProjectMemberRead'>;
export type MemberAdd = Schema<'ProjectMemberAdd'>;
export type MemberUpdate = Schema<'ProjectMemberUpdate'>;
export type CategoryRead = Schema<'ProjectCategoryRead'>;
export type CategoryCreate = Schema<'ProjectCategoryCreate'>;
export type CategoryUpdate = Schema<'ProjectCategoryUpdate'>;

type Members = Schema<'ProjectMembers'>;

const members = (id: string, memberId?: string) =>
  `/projects/${encodeURIComponent(id)}/members${memberId ? `/${encodeURIComponent(memberId)}` : ''}`;

/** Projects (D-135, D-138) and who works on them. Every change of a member answers with all of
 * them. Used only through this feature's hooks (Rule §8). */
export const projectsApi = {
  ...resourceApi<ProjectListItem, ProjectRead, ProjectCreate, ProjectUpdate>('/projects'),
  async members(id: string, signal?: AbortSignal): Promise<MemberRead[]> {
    const { data } = await apiClient.get<Members>(members(id), { signal });
    return data.items;
  },
  async addMember(id: string, body: MemberAdd): Promise<MemberRead[]> {
    const { data } = await apiClient.post<Members>(members(id), body);
    return data.items;
  },
  async changeMember(id: string, memberId: string, body: MemberUpdate): Promise<MemberRead[]> {
    const { data } = await apiClient.patch<Members>(members(id, memberId), body);
    return data.items;
  },
  async removeMember(id: string, memberId: string): Promise<void> {
    await apiClient.delete(members(id, memberId));
  },
};

/** The organization's types of projects, such as "BMS installation". */
export const categoriesApi = resourceApi<
  CategoryRead,
  CategoryRead,
  CategoryCreate,
  CategoryUpdate
>('/project-categories');
