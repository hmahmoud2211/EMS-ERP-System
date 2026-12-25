import type { QueryKey } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ActionItem, SheetChoice } from '@/components';
import { useRequestTypeChoice } from '@/features/approvals';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useRecordAction } from '@/hooks/useRecordAction';
import { usePermissions } from '@/permissions';

export interface SentForApproval {
  id: string;
  version: number;
  request_type_id: string | null;
}

export interface SendForApprovalOptions {
  /** What the approval engine calls the record. */
  entity: string;
  record: { id: string; version: number; status: string } | undefined;
  /** Whether the user may send it now: a draft, or one that was returned. */
  sendable: boolean;
  send: (sent: SentForApproval, headers: ActionHeaders) => Promise<unknown>;
  refresh: readonly QueryKey[];
}

/** Sending a purchase request or an order for approval, after asking which kind of request it is
 * where the organization has several. */
export function useSendForApproval({
  entity,
  record,
  sendable,
  send,
  refresh,
}: SendForApprovalOptions) {
  const { t } = useTranslation();
  const [choosing, setChoosing] = useState(false);
  const { run } = useRecordAction(send, refresh);
  // Without approvals there is nobody to send it to.
  const on = usePermissions().moduleOn('approvals') && sendable;
  // A returned one keeps its request type.
  const types = useRequestTypeChoice(entity, on && record?.status === 'draft').options;
  const submit = (requestTypeId: string | null) => {
    setChoosing(false);
    if (!record) return;
    const { id, version } = record;
    void run({
      send: { id, version, request_type_id: requestTypeId },
      done: t('approvals.records.sent'),
    });
  };
  const items: ActionItem[] = on
    ? [
        {
          key: 'submit',
          label: t('approvals.records.send'),
          icon: 'send-check-outline',
          onPress: () => (types.length > 0 ? setChoosing(true) : submit(null)),
        },
      ]
    : [];
  return {
    items,
    types: {
      visible: choosing,
      onClose: () => setChoosing(false),
      title: t('approvals.records.type'),
      choices: types.map(({ value, label }): SheetChoice<string> => ({ key: value, title: label })),
      onChoose: submit,
    },
  };
}
