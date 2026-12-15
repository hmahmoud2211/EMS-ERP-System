import { Directory, File, Paths } from 'expo-file-system';

import { logger } from '@/utils/logger';

const folder = () => new Directory(Paths.cache, 'opened-files');

/** Forgets the files opened on this device (SECURITY §15), such as when the session ends. */
export function clearOpenedFiles(): void {
  try {
    const opened = folder();
    if (opened.exists) opened.delete();
  } catch {
    logger.warn('files.wipe_failed');
  }
}

/** Downloads a file to show it. Only the last one opened is kept, in the app's own cache. */
export async function downloadToOpen(url: string, fileName: string): Promise<File> {
  clearOpenedFiles();
  const opened = folder();
  opened.create({ intermediates: true });
  // The name is the API's cleaned one; anything that could leave the folder still goes.
  const safe = fileName.replace(/[/\\:]/g, '_') || 'file';
  return File.downloadFileAsync(url, new File(opened, safe), { idempotent: true });
}

/** Drops the copy a picker made, once it is sent. */
export function dropLocalCopy(uri: string): void {
  try {
    const copy = new File(uri);
    if (uri.startsWith(Paths.cache.uri) && copy.exists) copy.delete();
  } catch {
    logger.warn('files.copy_left');
  }
}
