import { apiClient, type FileRead, resourceApi, type Schema } from '@/api';

export type QuotationListItem = Schema<'QuotationListItem'>;
export type QuotationRead = Schema<'QuotationRead'>;
export type RevisionRead = Schema<'RevisionRead'>;
export type RevisionSummary = Schema<'RevisionSummary'>;
export type RevisionStatus = Schema<'RevisionStatus'>;
export type SectionRead = Schema<'SectionRead'>;
export type LineRead = Schema<'LineRead'>;
export type LineKind = Schema<'LineKind'>;
export type CustomerSummary = Schema<'CustomerSummary'>;
export type QuotationCreate = Schema<'QuotationCreate'>;
export type QuotationUpdate = Schema<'QuotationUpdate'>;
export type SectionCreate = Schema<'SectionCreate'>;
export type SectionUpdate = Schema<'SectionUpdate'>;
export type LineCreate = Schema<'LineCreate'>;
export type LineUpdate = Schema<'LineUpdate'>;
export type QuotationSummary = Schema<'QuotationSummary'>;
export type PdfLanguage = NonNullable<Schema<'QuotationPdfCreate'>['language']>;

const one = (id: string) => `/quotations/${encodeURIComponent(id)}`;
const part = (id: string, kind: 'sections' | 'lines', partId?: string) =>
  `${one(id)}/${kind}${partId ? `/${encodeURIComponent(partId)}` : ''}`;

/** Quotations (D-126), their revisions, and their bills of quantities. Every change of a bill
 * answers with the whole quotation, its totals counted again. Used only through this feature's
 * hooks (Rule §8). */
export const quotationsApi = {
  ...resourceApi<QuotationListItem, QuotationRead, QuotationCreate, QuotationUpdate>('/quotations'),
  /** How many are in each status, and what they come to: over all that the list would show. */
  async summary(signal?: AbortSignal): Promise<QuotationSummary> {
    const { data } = await apiClient.get<QuotationSummary>('/quotations/summary', { signal });
    return data;
  },
  /** All of its revisions, the newest first. */
  async revisions(id: string, signal?: AbortSignal): Promise<RevisionSummary[]> {
    const { data } = await apiClient.get<Schema<'RevisionList'>>(`${one(id)}/revisions`, {
      signal,
    });
    return data.items;
  },
  async revision(id: string, revisionNo: number, signal?: AbortSignal): Promise<RevisionRead> {
    const url = `${one(id)}/revisions/${revisionNo}`;
    const { data } = await apiClient.get<RevisionRead>(url, { signal });
    return data;
  },
  async addSection(id: string, body: SectionCreate): Promise<QuotationRead> {
    const { data } = await apiClient.post<QuotationRead>(part(id, 'sections'), body);
    return data;
  },
  async changeSection(id: string, sectionId: string, body: SectionUpdate) {
    const { data } = await apiClient.patch<QuotationRead>(part(id, 'sections', sectionId), body);
    return data;
  },
  /** With its lines. */
  async removeSection(id: string, sectionId: string): Promise<QuotationRead> {
    const { data } = await apiClient.delete<QuotationRead>(part(id, 'sections', sectionId));
    return data;
  },
  async addLine(id: string, body: LineCreate): Promise<QuotationRead> {
    const { data } = await apiClient.post<QuotationRead>(part(id, 'lines'), body);
    return data;
  },
  async changeLine(id: string, lineId: string, body: LineUpdate): Promise<QuotationRead> {
    const { data } = await apiClient.patch<QuotationRead>(part(id, 'lines', lineId), body);
    return data;
  },
  async removeLine(id: string, lineId: string): Promise<QuotationRead> {
    const { data } = await apiClient.delete<QuotationRead>(part(id, 'lines', lineId));
    return data;
  },
  /** The revision as a PDF in the customer's language: kept once it is approved, a preview before
   * (D-127). */
  async pdf(id: string, revisionNo: number, language: PdfLanguage): Promise<FileRead> {
    const url = `${one(id)}/revisions/${revisionNo}/pdf`;
    const { data } = await apiClient.post<FileRead>(url, { language });
    return data;
  },
};
