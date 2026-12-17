import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { type ActionItem, useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useConfirm } from '@/hooks/useConfirm';
import { useRecordForm } from '@/hooks/useRecordForm';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';

import { type FolderRead, foldersApi } from '../api/documentsApi';
import { createFolderSchema, type FolderValues } from '../schemas/documentSchemas';
import { documents, folders, useFolderSource } from './useDocumentQueries';
import { useLevels } from './useLevels';

const MANAGE = 'documents.folders.manage';
const REFRESH = [folders.keys.all, documents.keys.all];

const toValues = (folder: FolderRead): FolderValues => ({
  name: folder.name,
  parent_id: folder.parent_id,
  confidentiality: folder.confidentiality,
});
const toBody = (values: FolderValues) => values;

/**
 * A new folder inside the one it was started from, or a folder's name, place, and level. A
 * folder's level covers everything in it, so raising it closes the documents there (D-092).
 */
export function useFolderFormScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const confirm = useConfirm();
  const { can } = usePermissions();
  const params = useLocalSearchParams<{ folderId?: string; parentId?: string }>();
  const parentId = params.parentId ?? null;
  const form = useRecordForm({
    param: 'folderId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: folders.useOne,
    send: { create: foldersApi.create, update: foldersApi.update },
    refresh: REFRESH,
    schema: createFolderSchema,
    empty: useMemo(
      () => ({ name: '', parent_id: parentId, confidentiality: 'internal' as const }),
      [parentId],
    ),
    toValues,
    toBody,
    apiFields: ['name', 'parent_id', 'confidentiality'],
    titles: {
      create: 'documents.folders.new',
      update: 'documents.folders.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const { record } = form;
  const startedIn = folders.useOne(parentId, can(MANAGE)).data;
  const parent = record ? record.ancestors.at(-1) : startedIn;
  const remove = useStepUpMutation((id: string) => foldersApi.remove(id), REFRESH);
  const ask = async (folder: FolderRead) => {
    const confirmed = await confirm({
      title: t('records.confirm.deleteTitle', { name: folder.name }),
      message: t('documents.folders.deleteMessage'),
      confirmLabel: t('actions.delete'),
      destructive: true,
    });
    if (!confirmed) return;
    try {
      await remove.mutateAsync(folder.id);
      toast(t('records.done.deleted'));
      router.dismissTo(ROUTES.documents);
    } catch (error) {
      if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
    }
  };
  const actions: ActionItem[] = record
    ? [
        {
          key: 'delete',
          label: t('actions.delete'),
          icon: 'delete-outline',
          destructive: true,
          onPress: () => void ask(record),
        },
      ]
    : [];
  return {
    screen: { ...form.screen, actions },
    control: form.form.control,
    levels: useLevels({ seenOnly: true }),
    parents: useFolderSource(),
    parentLabel: parent?.name ?? null,
  };
}
