import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';

import type { Schema } from '@/api';
import { ROUTES } from '@/config/routes';
import { usePeopleSource } from '@/features/employees';
import { type ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { type DocumentRead, documentsApi } from '../api/documentsApi';
import { createDocumentSchema, type DocumentValues } from '../schemas/documentSchemas';
import {
  type DocumentBody,
  EMPTY_DOCUMENT,
  toDocumentBody,
  toDocumentValues,
} from '../utils/documentValues';
import {
  documentLinks,
  documents,
  folders,
  useCategorySource,
  useFolderSource,
} from './useDocumentQueries';
import { useLevels } from './useLevels';

const FIELDS = Object.keys(EMPTY_DOCUMENT).filter(
  (field) => field !== 'is_new',
) as (keyof DocumentValues)[];

type LinkTo = Schema<'LinkTo'>;

const sender = (link: LinkTo | null) => ({
  create: ({ file_id, fields }: DocumentBody, headers?: ActionHeaders) =>
    documentsApi.create({ ...fields, file_id, ...(link && { link }) }, headers),
  update: (id: string, { fields, owner_user_id, version }: DocumentBody & { version: number }) =>
    documentsApi.update(id, { ...fields, owner_user_id, version }),
});

/** A new document opens in the form's place; an edited one is under it already. One started
 * from a record goes back to it, where it is now (D-125). */
const afterSave = (linked: boolean) => (document: DocumentRead, created: boolean) => {
  if ((!created || linked) && router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.document, params: { documentId: document.id } });
};

/** A new document in the folder or for the record it was started from, or a document's details. */
export function useDocumentFormScreen() {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const { folderId, recordType, recordId } = useLocalSearchParams<{
    folderId?: string;
    recordType?: string;
    recordId?: string;
  }>();
  const link = useMemo(
    () => (recordType && recordId ? { record_type: recordType, record_id: recordId } : null),
    [recordType, recordId],
  );
  const form = useRecordForm({
    param: 'documentId',
    permissions: { create: 'documents.create', update: 'documents.update' },
    useRecord: documents.useOne,
    send: useMemo(() => sender(link), [link]),
    refresh: [documents.keys.all, documentLinks.keys.all],
    schema: createDocumentSchema,
    empty: useMemo(() => ({ ...EMPTY_DOCUMENT, folder_id: folderId ?? null }), [folderId]),
    toValues: toDocumentValues,
    toBody: toDocumentBody,
    apiFields: FIELDS,
    titles: {
      create: 'documents.upload',
      update: 'documents.edit',
      created: 'documents.done.uploaded',
      saved: 'records.done.saved',
    },
    onSaved: afterSave(link !== null),
  });
  const { record } = form;
  const startedIn = folders.useOne(folderId, can('documents.view')).data;
  const { category, owner } = record ?? {};
  return {
    screen: form.screen,
    fields: {
      control: form.form.control,
      isNew: !form.editing,
      levels: useLevels(),
      folders: useFolderSource(),
      folderLabel: (record ? record.folder : startedIn)?.name ?? null,
      categories: useCategorySource(),
      categoryLabel: category ? name(category.name_en, category.name_ar) : null,
      people: usePeopleSource(),
      ownerLabel: owner?.display_name ?? null,
      // Choosing another owner reads the staff directory.
      canChangeOwner: form.editing && can('employees.directory.view'),
    },
  };
}
