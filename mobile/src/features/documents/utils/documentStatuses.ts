import type { Confidentiality, DocumentStatus } from '../api/documentsApi';

/** The statuses the list can be narrowed to, in the order a document goes through them. */
export const DOCUMENT_FILTERS: readonly DocumentStatus[] = [
  'draft',
  'in_review',
  'returned',
  'approved',
  'rejected',
  'archived',
];

/** From the most open to the most closed. */
export const LEVELS: readonly Confidentiality[] = ['internal', 'confidential', 'restricted'];

/** What can be done with a document in each status (`DOCUMENT` in the API's `enums.py`). */
export const canEdit = (status: DocumentStatus) => status !== 'in_review' && status !== 'archived';
export const canSubmit = (status: DocumentStatus) => status === 'draft' || status === 'returned';
export const canWithdraw = (status: DocumentStatus) =>
  status === 'in_review' || status === 'returned';
export const canArchive = (status: DocumentStatus) =>
  status === 'draft' || status === 'approved' || status === 'rejected';
