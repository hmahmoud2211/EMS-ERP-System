/** The device's files for tests: what exists, by URI, and what was sent where. `expo-file-system`
 * is native code, so `jest.setup.ts` puts this in its place. */
export const deviceFiles = new Map<string, { size: number }>();

export interface SentFile {
  uri: string;
  url: string;
  headers: Record<string, string>;
  /** Reports progress, from 0 to 1. */
  progress: (share: number) => void;
  /** Storage's answer. */
  answer: (status: number) => void;
  fail: () => void;
}

/** Uploads waiting for storage's answer, when `holdUploads` is on; else each succeeds at once. */
export const sentFiles: SentFile[] = [];
export const previewed: string[] = [];
export const device = { holdUploads: false, canPreview: true, downloadFails: false };

export function resetDeviceFiles(): void {
  deviceFiles.clear();
  sentFiles.length = 0;
  previewed.length = 0;
  Object.assign(device, { holdUploads: false, canPreview: true, downloadFails: false });
}

interface UploadOptions {
  headers?: Record<string, string>;
  signal?: AbortSignal;
  onProgress?: (data: { bytesSent: number; totalBytes: number }) => void;
}

const join = (parts: (string | { uri: string })[]) =>
  parts.map((part) => (typeof part === 'string' ? part : part.uri).replace(/\/$/, '')).join('/');

class Entry {
  readonly uri: string;
  constructor(...parts: (string | { uri: string })[]) {
    this.uri = join(parts);
  }
}

export class Directory extends Entry {
  private static made = new Set<string>();
  get exists() {
    return Directory.made.has(this.uri);
  }
  create() {
    Directory.made.add(this.uri);
  }
  delete() {
    Directory.made.delete(this.uri);
    for (const uri of deviceFiles.keys()) {
      if (uri.startsWith(`${this.uri}/`)) deviceFiles.delete(uri);
    }
  }
}

export class File extends Entry {
  static async downloadFileAsync(_url: string, to: File): Promise<File> {
    if (device.downloadFails) throw new Error('UnableToDownload');
    deviceFiles.set(to.uri, { size: 1 });
    return Promise.resolve(to);
  }
  get exists() {
    return deviceFiles.has(this.uri);
  }
  get size() {
    return deviceFiles.get(this.uri)?.size ?? 0;
  }
  delete() {
    deviceFiles.delete(this.uri);
  }
  canPreview() {
    return Promise.resolve(device.canPreview);
  }
  preview() {
    previewed.push(this.uri);
    return Promise.resolve();
  }
  upload(url: string, { headers = {}, signal, onProgress }: UploadOptions) {
    return new Promise<{ status: number; body: string }>((resolve, reject) => {
      signal?.addEventListener('abort', () => reject(new Error('cancelled')));
      const sent: SentFile = {
        uri: this.uri,
        url,
        headers,
        progress: (share) => onProgress?.({ bytesSent: share * 100, totalBytes: 100 }),
        answer: (status) => resolve({ status, body: '' }),
        fail: () => reject(new Error('network')),
      };
      sentFiles.push(sent);
      if (!device.holdUploads) sent.answer(200);
    });
  }
}

export const Paths = { cache: new Directory('file:///cache') };
