import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { SwipeAction } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { usePermissions } from '@/permissions';

import { type DocumentLinkRead, documentLinksApi } from '../api/documentsApi';
import { documentLinks } from './useDocumentQueries';

export interface LinkedRecord {
  /** The record's type, as the API names it, such as `crm.customer`. */
  type: string;
  id: string;
  /** Whether the user may change the record, as the API said with it. */
  canChange: boolean;
}

/** A record's documents of the library (D-125): those the user reads there, and its internal
 * ones. Whoever may change the record adds and removes them; a document removed stays in the
 * library. */
export function useRecordDocuments({ type, id, canChange }: LinkedRecord) {
  const { t } = useTranslation();
  const { can, moduleOn } = usePermissions();
  const shown = moduleOn('documents');
  const query = documentLinks.useList('', shown, { record_type: type, record_id: id });
  const unlink = useRecordAction(
    (linkId: string) => documentLinksApi.remove(linkId),
    [documentLinks.keys.all],
  );
  const params = { recordType: type, recordId: id };
  // Without the library, the user can only upload a new one.
  const pathname = can('documents.view') ? ROUTES.linkDocument : ROUTES.uploadDocument;
  const adds = canChange && (can('documents.view') || can('documents.create'));
  const remove = (link: DocumentLinkRead) =>
    void unlink.run({
      send: link.id,
      confirm: {
        title: t('documents.records.removeTitle', { title: link.document.title }),
        message: t('documents.records.removeMessage'),
        confirmLabel: t('documents.records.remove'),
        destructive: true,
      },
      done: t('documents.records.removed'),
    });
  return {
    shown,
    query,
    add: adds && {
      label: t('documents.records.add'),
      onPress: () => router.push({ pathname, params }),
    },
    open: ({ document }: DocumentLinkRead) =>
      router.push({ pathname: ROUTES.document, params: { documentId: document.id } }),
    removal: (link: DocumentLinkRead): SwipeAction | undefined =>
      canChange
        ? {
            label: t('documents.records.remove'),
            icon: 'link-variant-off',
            tone: 'danger',
            onPress: () => remove(link),
          }
        : undefined,
  };
}
