import { apiClient } from './client';

/** The API adds the records one by one while the app waits. */
const timeout = 120_000;

export interface FileImportApi<Check> {
  /** Changes nothing: what would go wrong, row by row. */
  check: (fileId: string, signal?: AbortSignal) => Promise<Check>;
  /** Everything in the file, or nothing. */
  run: (fileId: string, headers: Record<string, string>) => Promise<void>;
}

/** Importing from a file already uploaded for it (D-112, D-132), such as `/customer-imports`. */
export function fileImportApi<Check>(path: string): FileImportApi<Check> {
  return {
    async check(fileId, signal) {
      const body = { file_id: fileId };
      const url = `${path}/actions/check`;
      const { data } = await apiClient.post<Check>(url, body, { signal, timeout });
      return data;
    },
    async run(fileId, headers) {
      await apiClient.post(path, { file_id: fileId }, { headers, timeout });
    },
  };
}
