import { router } from 'expo-router';
import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useToday } from '@/hooks/useToday';
import { useFormatters } from '@/localization';

import type { OpportunityListItem } from '../api/crmApi';
import { useCrmText } from './useCrmText';

/** How an opportunity shows on the board, in a list, and in the calendar. */
export function useOpportunityRow() {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useCrmText();
  const today = useToday();
  return useCallback(
    (opportunity: OpportunityListItem) => {
      const { stage, expected_close_on: closing, closed_at: closed } = opportunity;
      const open = stage.outcome === 'open';
      const when = closed
        ? t('crm.opportunities.closed', { date: format.date(closed) })
        : closing && t('crm.opportunities.closes', { date: format.calendarDate(closing) });
      return {
        title: opportunity.title,
        customer: text.named(opportunity.customer) ?? opportunity.customer.number,
        value: text.money(opportunity.value),
        when,
        /** Still open after the day it was expected to close. */
        late: open && closing !== null && closing < today,
        likely: open ? text.percent(opportunity.probability) : null,
        share: Number(opportunity.probability) / 100,
        owner: opportunity.owner?.display_name ?? null,
        stage,
        stageName: text.named(stage) ?? '',
        /** The same in fewer words, for a row that a badge takes room from. */
        shortly:
          !closed && closing
            ? t('crm.opportunities.closesShort', { date: format.calendarDate(closing) })
            : when,
        open: () =>
          router.push({
            pathname: ROUTES.opportunity,
            params: { opportunityId: opportunity.id },
          }),
      };
    },
    [t, format, text, today],
  );
}
export type OpportunityText = ReturnType<ReturnType<typeof useOpportunityRow>>;
