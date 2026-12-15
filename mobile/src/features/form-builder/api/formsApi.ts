import { apiClient, resourceApi, type Schema } from '@/api';

export type FormRead = Schema<'FormDefinitionRead'>;
export type FormVersionListItem = Schema<'FormVersionListItem'>;
export type FormVersionRead = Schema<'FormVersionRead'>;
export type FormSectionData = Schema<'FormSection'>;
export type FormFieldData = FormSectionData['fields'][number];

type Headers = Record<string, string>;

/** The forms that requests are filled in with (D-090). Used only through this feature's hooks
 * (Rule §8). */
export const formsApi = resourceApi<
  FormRead,
  FormRead,
  Schema<'FormDefinitionCreate'>,
  Schema<'FormDefinitionUpdate'>
>('/form-definitions', 'code');

const version = (id: string) => `/form-versions/${encodeURIComponent(id)}`;
const versionsOf = (formId: string) => `/form-definitions/${encodeURIComponent(formId)}/versions`;

/** A form's versions: a draft is edited, then published for good. */
export const formVersionsApi = {
  async list(formId: string, signal?: AbortSignal): Promise<FormVersionListItem[]> {
    const { data } = await apiClient.get<FormVersionListItem[]>(versionsOf(formId), { signal });
    return data;
  },
  /** A new draft, with the published version's fields if there is one. */
  async createDraft(formId: string, headers: Headers): Promise<FormVersionRead> {
    const url = versionsOf(formId);
    const { data } = await apiClient.post<FormVersionRead>(url, undefined, { headers });
    return data;
  },
  async get(id: string, signal?: AbortSignal): Promise<FormVersionRead> {
    const { data } = await apiClient.get<FormVersionRead>(version(id), { signal });
    return data;
  },
  async replaceSections(id: string, sections: FormSectionData[]): Promise<FormVersionRead> {
    const { data } = await apiClient.put<FormVersionRead>(`${version(id)}/sections`, { sections });
    return data;
  },
  async publish(id: string, headers: Headers): Promise<FormVersionRead> {
    const url = `${version(id)}/actions/publish`;
    const { data } = await apiClient.post<FormVersionRead>(url, undefined, { headers });
    return data;
  },
};
