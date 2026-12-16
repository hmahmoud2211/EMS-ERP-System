import type { FileRead } from '@/api';
import { storedUploads, type UploadItem } from '@/utils/uploads';

/** A record's papers as its form starts with them, without one the virus check refused: the API
 * takes it out of the record once it is no longer sent. */
export function storedPapers(files: readonly FileRead[]): UploadItem[] {
  return storedUploads(files.filter((file) => file.status !== 'rejected'));
}
