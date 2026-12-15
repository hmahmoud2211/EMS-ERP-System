import { syntheticFile } from '@tests/utils/files';
import { adminBootstrap } from '@tests/utils/fixtures';

import type {
  CategoryRead,
  DocumentListItem,
  DocumentRead,
  DocumentVersion,
  FolderRead,
  RetentionPolicyRead,
} from '../api/documentsApi';

// Synthetic documents as the API returns them (Rule §25: no real people or papers).
const AT = '2026-12-01T09:00:00Z';
export const DANA = { id: 'u-dana', email: 'dana@example.test', display_name: 'Dana (synthetic)' };

export const EDITOR_GRANTS = {
  'documents.view': 'organization',
  'documents.create': 'organization',
  'documents.update': 'organization',
  'documents.delete': 'organization',
  'approvals.requests.create': 'organization',
};
export const EDITOR = adminBootstrap(EDITOR_GRANTS, ['documents', 'approvals']);
export const MANAGER = adminBootstrap(
  {
    ...EDITOR_GRANTS,
    'settings.view': 'organization',
    'documents.folders.manage': 'organization',
    'documents.retention.manage': 'organization',
  },
  ['documents', 'approvals', 'settings'],
);

export function syntheticFolder(id: string, overrides: Partial<FolderRead> = {}): FolderRead {
  return {
    id,
    name: `${id} (synthetic)`,
    confidentiality: 'internal',
    parent_id: null,
    version: 1,
    created_at: AT,
    updated_at: AT,
    ancestors: [],
    ...overrides,
  };
}

export function syntheticDocument(overrides: Partial<DocumentRead> = {}): DocumentRead {
  return {
    id: 'doc-1',
    number: 'DOC-2026-0001',
    title: 'Pump manual (synthetic)',
    folder_id: null,
    category: { id: 'cat-1', code: 'MANUAL', name_en: 'Manuals', name_ar: null },
    confidentiality: 'internal',
    status: 'draft',
    tags: ['pump', 'site'],
    expires_on: '2027-03-01',
    owner: DANA,
    current_version_no: 2,
    file: syntheticFile('manual'),
    version: 5,
    created_at: AT,
    updated_at: AT,
    description: 'How the pump is run.',
    remind_days_before: 30,
    folder: null,
    effective_confidentiality: 'internal',
    retention_policy: null,
    retained_until: null,
    approval: null,
    can_update: true,
    can_delete: true,
    ...overrides,
  };
}

const { description, remind_days_before, folder, ...rest } = syntheticDocument();
const { effective_confidentiality, retention_policy, retained_until, ...most } = rest;
const { approval, can_update, can_delete, ...listed } = most;
export const LISTED: DocumentListItem = listed;

export const VERSIONS: DocumentVersion[] = [
  {
    version_no: 2,
    file: syntheticFile('manual'),
    change_note: 'New valve',
    approved_at: null,
    created_by: DANA,
    created_at: AT,
  },
  {
    version_no: 1,
    file: syntheticFile('manual-old'),
    change_note: null,
    approved_at: AT,
    created_by: DANA,
    created_at: '2026-11-01T09:00:00Z',
  },
];

export const CATEGORY: CategoryRead = {
  id: 'cat-1',
  code: 'MANUAL',
  name_en: 'Manuals',
  name_ar: null,
  retention_policy_id: 'policy-1',
  active: true,
  version: 2,
  created_at: AT,
  updated_at: AT,
};

export const POLICY: RetentionPolicyRead = {
  id: 'policy-1',
  code: 'YEAR',
  name_en: 'One year (synthetic)',
  name_ar: null,
  retain_days: 365,
  action: 'review',
  active: true,
  version: 1,
  created_at: AT,
  updated_at: AT,
};
