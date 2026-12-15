/** The file types the API takes, by extension (SECURITY §11): pickers often don't know a type. */
const OFFICE = 'application/vnd.openxmlformats-officedocument';
const TYPES: Readonly<Record<string, string>> = {
  jpg: 'image/jpeg',
  jpeg: 'image/jpeg',
  png: 'image/png',
  webp: 'image/webp',
  pdf: 'application/pdf',
  docx: `${OFFICE}.wordprocessingml.document`,
  xlsx: `${OFFICE}.spreadsheetml.sheet`,
  pptx: `${OFFICE}.presentationml.presentation`,
  txt: 'text/plain',
  csv: 'text/csv',
  dwg: 'image/vnd.dwg',
  dxf: 'image/vnd.dxf',
};

export function extensionOf(fileName: string): string {
  return /\.([a-z0-9]+)$/i.exec(fileName)?.[1]?.toLowerCase() ?? '';
}

/** The type to declare for a file: its extension's, else what the picker said. The API checks the
 * content itself. */
export function contentTypeOf(fileName: string, reported?: string | null): string {
  return TYPES[extensionOf(fileName)] ?? reported ?? 'application/octet-stream';
}

/** A name for a photo that came without one, such as one just taken. */
export function photoName(contentType: string | null | undefined, at: Date): string {
  const extension = contentType === 'image/png' ? 'png' : 'jpg';
  const stamp = at.toISOString().slice(0, 19).replace(/[-:]/g, '').replace('T', '-');
  return `photo-${stamp}.${extension}`;
}
