/** A file in a form's field: sent already, on its way, or failed. */
export interface UploadItem {
  key: string;
  /** Once it is uploaded: what the API takes. */
  fileId: string | null;
  name: string;
  size: number | null;
  state: 'uploading' | 'done' | 'failed';
  /** Why it failed, translated. */
  problem?: string;
}

/** Files a record has already, as a form's starting value. */
export function storedUploads(
  files: readonly { id: string; file_name: string; size_bytes: number }[],
): UploadItem[] {
  return files.map((file) => ({
    key: file.id,
    fileId: file.id,
    name: file.file_name,
    size: file.size_bytes,
    state: 'done',
  }));
}

export function isUploadList(value: unknown): value is UploadItem[] {
  return (
    Array.isArray(value) &&
    value.every((item) => typeof item === 'object' && item !== null && 'state' in item)
  );
}

/** The ids of the files that arrived. */
export function uploadedIds(items: readonly UploadItem[]): string[] {
  return items.flatMap((item) => (item.fileId === null ? [] : [item.fileId]));
}

/** What stops the form: a file still on its way, or one that failed. */
export function uploadProblem(items: readonly UploadItem[]): 'uploading' | 'failed' | null {
  if (items.some((item) => item.state === 'uploading')) return 'uploading';
  return items.some((item) => item.state === 'failed') ? 'failed' : null;
}
