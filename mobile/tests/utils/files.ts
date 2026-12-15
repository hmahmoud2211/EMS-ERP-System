import type { FileRead } from '@/api';

import { envelope, type MockAnswer, type MockHandler } from './mockTransport';

/** A stored file as the API describes it. */
export function syntheticFile(id: string, overrides: Partial<FileRead> = {}): FileRead {
  return {
    id,
    file_name: `${id}.pdf`,
    content_type: 'application/pdf',
    size_bytes: 2_400_000,
    status: 'available',
    created_at: '2026-12-14T09:00:00Z',
    ...overrides,
  };
}

const SESSIONS = '/files/upload-sessions';

/** The API's side of uploads (API_CONVENTIONS §11): each file becomes `file-<its name>`. */
export const uploadRoutes: Record<string, MockAnswer | MockHandler> = {
  [`post ${SESSIONS}`]: (config) => {
    const { file_name } = JSON.parse(String(config.data)) as { file_name: string };
    if (file_name.endsWith('.exe')) {
      const detail = {
        field: 'content_type',
        code: 'invalid',
        message: 'This type isn’t allowed.',
      };
      return { status: 422, data: envelope('validation_error', 'Check the fields.', [detail]) };
    }
    return {
      status: 201,
      data: {
        upload_session_id: file_name,
        upload_url: `https://storage.example.test/${file_name}?signed=secret`,
        required_headers: { 'Content-Type': 'application/pdf' },
        expires_at: '2099-01-01T00:00:00Z',
      },
    };
  },
};

/** Adds the answer that completes the upload of `name`, as `file-<name>`. */
export function completing(name: string): Record<string, MockAnswer> {
  return {
    [`post ${SESSIONS}/${name}/actions/complete`]: {
      status: 200,
      data: syntheticFile(`file-${name}`, { file_name: name }),
    },
  };
}
