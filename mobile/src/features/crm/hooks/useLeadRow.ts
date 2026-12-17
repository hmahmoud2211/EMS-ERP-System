import { router } from 'expo-router';
import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { joinDetails } from '@/localization';

import type { LeadListItem } from '../api/crmApi';
import { useCrmText } from './useCrmText';

/** How a lead shows in a list: what is needed, by whom, and where it came from. */
export function useLeadRow() {
  const { t } = useTranslation();
  const text = useCrmText();
  const status = useLifecycleLabel();
  return useCallback(
    (lead: LeadListItem) => {
      const title = lead.subject;
      const subtitle = joinDetails([lead.company_name, lead.contact_name]) || lead.number;
      const meta = joinDetails([
        text.money(lead.value),
        text.named(lead.source),
        lead.owner?.display_name,
      ]);
      return {
        title,
        subtitle,
        meta: meta || undefined,
        status: lead.status,
        accessibilityLabel: [title, subtitle, meta, status(lead.status)]
          .filter(Boolean)
          .join(t('app.listSeparator')),
        onPress: () => router.push({ pathname: ROUTES.lead, params: { leadId: lead.id } }),
      };
    },
    [t, text, status],
  );
}
export type LeadText = ReturnType<ReturnType<typeof useLeadRow>>;
