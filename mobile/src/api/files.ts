import { File } from 'expo-file-system';

import { apiClient } from './client';
import { ApiError } from './errors';
import type { Schema } from './types';

export type FileRead = Schema<'FileRead'>;

/** A file on the device, ready to send: a copy the picker made in the app's cache. */
export interface LocalFile {
  uri: string;
  name: string;
  size: number;
  contentType: string;
}

export interface UploadOptions {
  signal?: AbortSignal;
  /** How much has been sent, from 0 to 1. */
  onProgress?: (share: number) => void;
}

/** Sends the bytes straight to private storage, on the URL signed for this one file: not through
 * the API, and without its token (API_CONVENTIONS §11). */
async function sendBytes(
  session: Schema<'UploadSessionRead'>,
  file: LocalFile,
  { signal, onProgress }: UploadOptions,
): Promise<void> {
  const answer = await new File(file.uri)
    .upload(session.upload_url, {
      httpMethod: 'PUT',
      headers: session.required_headers,
      signal,
      onProgress: ({ bytesSent, totalBytes }) => {
        if (totalBytes > 0) onProgress?.(bytesSent / totalBytes);
      },
    })
    .catch(() => {
      const kind = signal?.aborted ? 'cancelled' : 'network';
      throw new ApiError({ kind, code: kind === 'network' ? 'network_error' : 'cancelled' });
    });
  // Storage answers in XML, and its text may name the URL: only the status is kept.
  if (answer.status < 200 || answer.status > 299) {
    throw new ApiError({ kind: 'response', code: 'upload_failed', status: answer.status });
  }
}

/** Files (D-092): uploaded for a purpose, such as `documents.version`, then given by id to the
 * record they belong to; and downloaded through a short-lived URL. */
export const filesApi = {
  async upload(purpose: string, file: LocalFile, options: UploadOptions = {}): Promise<FileRead> {
    const { signal } = options;
    const { data: session } = await apiClient.post<Schema<'UploadSessionRead'>>(
      '/files/upload-sessions',
      { purpose, file_name: file.name, content_type: file.contentType, size_bytes: file.size },
      { signal },
    );
    await sendBytes(session, file, options);
    const url = `/files/upload-sessions/${session.upload_session_id}/actions/complete`;
    const { data } = await apiClient.post<FileRead>(url, undefined, { signal });
    return data;
  },
  /** Good for a few minutes, for whoever holds it: never shown, logged, or kept. */
  async downloadUrl(fileId: string): Promise<string> {
    const url = `/files/${encodeURIComponent(fileId)}/download-url`;
    const { data } = await apiClient.get<Schema<'DownloadUrlRead'>>(url);
    return data.url;
  },
};
