import { apiClient, type Schema } from '@/api';

export type CustomerImportCheck = Schema<'CustomerImportCheck'>;

const PATH = '/customer-imports';
/** The API adds the customers one by one while the app waits. */
const timeout = 120_000;

/** Importing customers and their contacts from a file already uploaded for it (Q-013, D-132). */
export const customerImportsApi = {
  /** Changes nothing: what would go wrong, row by row. */
  async check(fileId: string, signal?: AbortSignal): Promise<CustomerImportCheck> {
    const body = { file_id: fileId };
    const url = `${PATH}/actions/check`;
    const { data } = await apiClient.post<CustomerImportCheck>(url, body, { signal, timeout });
    return data;
  },
  /** Every customer in the file, or none. */
  async run(fileId: string, headers: Record<string, string>): Promise<void> {
    await apiClient.post(PATH, { file_id: fileId }, { headers, timeout });
  },
};
