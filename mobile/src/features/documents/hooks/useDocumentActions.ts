import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { type AppRoute, ROUTES } from '@/config/routes';
import { useRequestCatalogQuery } from '@/features/approvals';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import type { DocumentRead } from '../api/documentsApi';
import { canArchive, canEdit, canSubmit, canWithdraw } from '../utils/documentStatuses';
import { useDocumentChange } from './useDocumentChange';

const DOCUMENT_TYPE = 'documents.document';

type ActionKey =
  | 'submit'
  | 'newVersion'
  | 'edit'
  | 'withdraw'
  | 'downloads'
  | 'retention'
  | 'archive'
  | 'restore'
  | 'delete';

/**
 * What the user may do with a document now: the API says whether they may change or delete it
 * (`can_update`, `can_delete`), and its status says what fits (D-092).
 */
export function useDocumentActions(
  document: DocumentRead | undefined,
  /** Whether its workflow lets it be withdrawn while in review; unknown to those outside it. */
  cancellable: boolean,
) {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can, moduleOn } = usePermissions();
  const { send, run, ask } = useDocumentChange(document);
  const [sheet, setSheet] = useState<'withdraw' | 'submit' | null>(null);
  const close = () => setSheet(null);
  const approvable = moduleOn('approvals') && can('approvals.requests.create');
  const routes = useRequestCatalogQuery(approvable, DOCUMENT_TYPE).data ?? [];
  const items: ActionItem[] = [];
  if (document) {
    const { status, can_update: mayChange } = document;
    const add = (when: boolean, key: ActionKey, icon: ActionItem['icon'], onPress: () => void) => {
      const destructive = key === 'delete';
      if (when) {
        items.push({ key, label: t(`documents.actions.${key}`), icon, destructive, onPress });
      }
    };
    const open = (pathname: AppRoute) => () =>
      router.push({ pathname, params: { documentId: document.id } });
    const submit = () => {
      // With one way to go, or a returned document going back into its approval, just confirm.
      if (status === 'draft' && routes.length > 1) setSheet('submit');
      else void ask('submit');
    };
    const editable = mayChange && canEdit(status);
    add(mayChange && canSubmit(status) && moduleOn('approvals'), 'submit', 'send-outline', submit);
    add(editable, 'newVersion', 'upload-outline', open(ROUTES.newDocumentVersion));
    add(editable, 'edit', 'pencil-outline', open(ROUTES.editDocument));
    const withdrawable = canWithdraw(status) && (status === 'returned' || cancellable);
    add(mayChange && withdrawable, 'withdraw', 'cancel', () => setSheet('withdraw'));
    add(mayChange, 'downloads', 'history', open(ROUTES.documentDownloads));
    const keeps = can('documents.retention.manage');
    add(keeps, 'retention', 'clock-outline', open(ROUTES.documentRetention));
    add(mayChange && canArchive(status), 'archive', 'archive-outline', () => void ask('archive'));
    const archived = mayChange && status === 'archived';
    add(archived, 'restore', 'backup-restore', () => void ask('restore'));
    const deletable = document.can_delete && !canWithdraw(status);
    add(deletable, 'delete', 'delete-outline', () => void ask('delete'));
  }
  return {
    items,
    withdraw: {
      visible: sheet === 'withdraw',
      onClose: close,
      onSubmit: async (comment: string | null) => {
        await send({ name: 'withdraw', comment });
        close();
      },
    },
    submit: {
      visible: sheet === 'submit',
      onClose: close,
      choices: routes.map((type) => ({ key: type.id, title: name(type.name_en, type.name_ar) })),
      onChoose: (requestTypeId: string) => {
        close();
        void run({ name: 'submit', request_type_id: requestTypeId });
      },
    },
  };
}
