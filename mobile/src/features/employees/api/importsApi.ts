import { apiClient, type Schema } from '@/api';

export type ImportCheckRead = Schema<'EmployeeImportCheck'>;
export type ImportIssue = Schema<'ImportIssue'>;

const PATH = '/employee-imports';
/** The API adds the employees one by one while the app waits. */
const timeout = 120_000;

/** Importing employees from a file already uploaded for it (D-112). */
export const importsApi = {
  /** Changes nothing: what would go wrong, row by row. */
  async check(fileId: string, signal?: AbortSignal): Promise<ImportCheckRead> {
    const body = { file_id: fileId };
    const url = `${PATH}/actions/check`;
    const { data } = await apiClient.post<ImportCheckRead>(url, body, { signal, timeout });
    return data;
  },
  /** Everyone in the file, or nobody. */
  async run(fileId: string, headers: Record<string, string>): Promise<void> {
    await apiClient.post(PATH, { file_id: fileId }, { headers, timeout });
  },
};
