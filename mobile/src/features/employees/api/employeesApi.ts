import { apiClient, resourceApi, type Schema } from '@/api';

export type EmployeeListItem = Schema<'EmployeeListItem'>;
export type EmployeeRead = Schema<'EmployeeRead'>;
export type EmployeeCreate = Schema<'EmployeeCreate'>;
export type EmployeeStatus = Schema<'EmployeeStatus'>;
export type DirectoryEntry = Schema<'DirectoryEntry'>;
export type ReportingLine = Schema<'ReportingLine'>;

/**
 * Employee records (PERMISSIONS §4.2): HR's full records, sorted by code, and their employment
 * actions. Used only through this feature's hooks (Rule §8).
 */
export const employeesApi = {
  ...resourceApi<EmployeeListItem, EmployeeRead, EmployeeCreate, Schema<'EmployeeUpdate'>>(
    '/employees',
    'employee_code',
  ),
  async endEmployment(id: string, body: Schema<'EndEmploymentRequest'>): Promise<EmployeeRead> {
    const path = `/employees/${encodeURIComponent(id)}/actions/end-employment`;
    const { data } = await apiClient.post<EmployeeRead>(path, body);
    return data;
  },
};

/** The directory everyone internal may read: basic fields of active employees, by name. */
export const directoryApi = {
  ...resourceApi<DirectoryEntry, DirectoryEntry, never, never>(
    '/employee-directory',
    'full_name_en',
  ),
  /** The managers up the chain, nearest first, and the direct reports. */
  async reportingLine(id: string, signal?: AbortSignal): Promise<ReportingLine> {
    const path = `/employee-directory/${encodeURIComponent(id)}/reporting-line`;
    const { data } = await apiClient.get<ReportingLine>(path, { signal });
    return data;
  },
};
