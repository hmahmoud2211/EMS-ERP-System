import { getDocumentAsync } from 'expo-document-picker';
import { File } from 'expo-file-system';
import {
  type ImagePickerAsset,
  launchCameraAsync,
  launchImageLibraryAsync,
  requestCameraPermissionsAsync,
} from 'expo-image-picker';

import type { LocalFile } from '@/api';
import { contentTypeOf, photoName } from '@/utils/fileTypes';

export type FileSource = 'files' | 'photos' | 'camera';

/** The user said no to the camera; the system asks only once. */
export class CameraRefusedError extends Error {}

const sizeOf = (uri: string, reported: number | undefined) => reported ?? new File(uri).size;

function fromPhoto(asset: ImagePickerAsset): LocalFile {
  const name = asset.fileName ?? photoName(asset.mimeType, new Date());
  const contentType = asset.mimeType ?? contentTypeOf(name);
  return { uri: asset.uri, name, size: sizeOf(asset.uri, asset.fileSize), contentType };
}

/** Photos are sent as JPEG, a little smaller than the camera's; the API removes their location. */
const PHOTO = { mediaTypes: 'images', quality: 0.8, exif: false } as const;

/** Lets the user choose up to `limit` files, from one place; none when they change their mind. */
export async function pickFiles(source: FileSource, limit: number): Promise<LocalFile[]> {
  if (source === 'files') {
    const picked = await getDocumentAsync({ multiple: limit > 1, copyToCacheDirectory: true });
    return (picked.assets ?? []).slice(0, limit).map((asset) => ({
      uri: asset.uri,
      name: asset.name,
      size: sizeOf(asset.uri, asset.size),
      contentType: contentTypeOf(asset.name, asset.mimeType),
    }));
  }
  if (source === 'camera') {
    const { granted } = await requestCameraPermissionsAsync();
    if (!granted) throw new CameraRefusedError();
    const taken = await launchCameraAsync(PHOTO);
    return (taken.assets ?? []).map(fromPhoto);
  }
  const chosen = await launchImageLibraryAsync({
    ...PHOTO,
    allowsMultipleSelection: limit > 1,
    selectionLimit: limit,
  });
  return (chosen.assets ?? []).slice(0, limit).map(fromPhoto);
}
