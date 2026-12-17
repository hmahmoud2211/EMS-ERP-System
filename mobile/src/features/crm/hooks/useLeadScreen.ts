import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ActionItem, AppIconName } from '@/components';
import { ROUTES } from '@/config/routes';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { type LeadRead, leadsApi } from '../api/crmApi';
import { leads, VIEW } from './useCrmQueries';

const REFRESH = [leads.keys.all];
type Step = { name: 'contact' | 'reopen'; id: string; version: number };

/** One lead, and what the user may do with it where it stands (D-122). */
export function useLeadScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const { leadId = '' } = useLocalSearchParams<{ leadId: string }>();
  const [asking, setAsking] = useState(false);
  const allowed = can(VIEW);
  const query = leads.useOne(leadId, allowed);
  const lead = query.data;
  const step = useRecordAction(
    ({ name, id, version }: Step, headers) => leadsApi.act(id, name, { version }, headers),
    REFRESH,
  );
  const disqualify = useStepUpMutation(
    ({ id, ...body }: { id: string; version: number; reason: string }, headers) =>
      leadsApi.act(id, 'disqualify', body, headers),
    REFRESH,
  );
  const removing = useDeleteAction({
    send: leadsApi.remove,
    refresh: REFRESH,
    record: lead?.can_delete ? lead : null,
    name: lead?.subject ?? '',
    message: t('crm.leads.deleteMessage'),
    onDeleted: () => goBack(ROUTES.leads),
  });
  const items = (record: LeadRead): ActionItem[] => {
    const { id, version, status, can_update: changes } = record;
    const open = status === 'new' || status === 'contacted';
    const item = (
      when: boolean,
      key: 'contact' | 'qualify' | 'disqualify' | 'edit' | 'reopen',
      icon: AppIconName,
      onPress: () => void,
    ) => (when ? [{ key, label: t(`crm.leads.actions.${key}`), icon, onPress }] : []);
    const send = (name: Step['name']) => () =>
      void step.run({ send: { name, id, version }, done: t(`crm.leads.done.${name}`) });
    const params = { leadId: id };
    return [
      ...item(record.can_qualify && open, 'qualify', 'check-circle-outline', () =>
        router.push({ pathname: ROUTES.qualifyLead, params }),
      ),
      ...item(changes && status === 'new', 'contact', 'phone-outline', send('contact')),
      ...item(changes && open, 'edit', 'pencil-outline', () =>
        router.push({ pathname: ROUTES.editLead, params }),
      ),
      ...item(changes && open, 'disqualify', 'close-circle-outline', () => setAsking(true)),
      ...item(changes && status === 'disqualified', 'reopen', 'backup-restore', send('reopen')),
      ...removing,
    ];
  };
  return {
    allowed,
    query,
    lead,
    actions: lead ? items(lead) : [],
    disqualify: {
      visible: asking,
      onClose: () => setAsking(false),
      onSubmit: async (reason: string | null) => {
        if (!lead) return;
        const { id, version } = lead;
        await disqualify.mutateAsync({ id, version, reason: reason ?? '' });
        setAsking(false);
      },
    },
  };
}
