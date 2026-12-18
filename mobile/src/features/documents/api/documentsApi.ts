import { apiClient, type ListResponse, type PageRequest, resourceApi, type Schema } from '@/api';

export type DocumentListItem = Schema<'DocumentListItem'>;
export type DocumentRead = Schema<'DocumentRead'>;
export type DocumentStatus = Schema<'DocumentStatus'>;
export type DocumentVersion = Schema<'VersionRead'>;
export type DocumentDownload = Schema<'DocumentDownloadRead'>;
export type Confidentiality = Schema<'Confidentiality'>;
export type FolderListItem = Schema<'FolderListItem'>;
export type FolderRead = Schema<'FolderRead'>;
export type CategoryRead = Schema<'CategoryRead'>;
export type RetentionPolicyRead = Schema<'RetentionPolicyRead'>;
export type RetentionAction = Schema<'RetentionAction'>;
export type DocumentLinkRead = Schema<'DocumentLinkRead'>;

type Headers = Record<string, string>;
const inDocument = (id: string, part: string) => `/documents/${encodeURIComponent(id)}/${part}`;

/** Documents (D-092): what the user may read, their versions, and who downloaded them. Used only
 * through this feature's hooks (Rule §8). */
export const documentsApi = {
  ...resourceApi<
    DocumentListItem,
    DocumentRead,
    Schema<'DocumentCreate'>,
    Schema<'DocumentUpdate'>
  >('/documents'),
  async versions(id: string, signal?: AbortSignal): Promise<DocumentVersion[]> {
    const url = inDocument(id, 'versions');
    const { data } = await apiClient.get<Schema<'VersionList'>>(url, { signal });
    return data.items;
  },
  async addVersion(
    id: string,
    body: Schema<'VersionCreate'>,
    headers?: Headers,
  ): Promise<DocumentRead> {
    const { data } = await apiClient.post<DocumentRead>(inDocument(id, 'versions'), body, {
      headers,
    });
    return data;
  },
  downloads(id: string, request: PageRequest): Promise<ListResponse<DocumentDownload>> {
    const url = inDocument(id, 'downloads');
    return resourceApi<DocumentDownload, never, never, never>(url).list('', request);
  },
};

export const foldersApi = resourceApi<
  FolderListItem,
  FolderRead,
  Schema<'FolderCreate'>,
  Schema<'FolderUpdate'>
>('/document-folders');

export const categoriesApi = resourceApi<
  CategoryRead,
  CategoryRead,
  Schema<'CategoryCreate'>,
  Schema<'CategoryUpdate'>
>('/document-categories');

export const retentionPoliciesApi = resourceApi<
  RetentionPolicyRead,
  RetentionPolicyRead,
  Schema<'RetentionPolicyCreate'>,
  Schema<'RetentionPolicyUpdate'>
>('/retention-policies');

/** Documents of other modules' records (D-125): `record_type` and `record_id` filter the list. */
export const documentLinksApi = resourceApi<
  DocumentLinkRead,
  DocumentLinkRead,
  Schema<'DocumentLinkCreate'>,
  never
>('/document-links');
