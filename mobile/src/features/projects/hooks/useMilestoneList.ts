import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import { ROUTES } from '@/config/routes';

import type { MilestoneRead, PaymentRead } from '../api/planApi';
import { useMilestonesQuery } from './usePlanQueries';
import { useProjectText } from './useProjectText';

/** The milestones of a project, each opening for whoever plans it, and the contract's payments,
 * each with the milestone it waits for. */
export function useMilestoneList(projectId: string, plans: boolean) {
  const { t } = useTranslation();
  const text = useProjectText();
  const query = useMilestonesQuery(projectId);
  const items = query.data?.items ?? [];
  const payments = query.data?.contract_payments ?? [];
  const when = ({ reached_on: reached, due_on: due, overdue }: MilestoneRead) => {
    if (reached) return t('projects.milestones.reachedOn', { day: text.day(reached) });
    return t(overdue ? 'projects.list.late' : 'projects.list.due', { day: text.day(due) });
  };
  return {
    query,
    list: wholeListQuery(query, items),
    payments,
    milestone: (item: MilestoneRead) => ({
      title: item.name,
      subtitle: when(item),
      meta: payments.find(({ id }) => id === item.contract_milestone_id)?.title,
      icon: item.reached_on ? ('check-circle-outline' as const) : ('flag-checkered' as const),
      onPress: plans
        ? () =>
            router.push({
              pathname: ROUTES.projectMilestone,
              params: { projectId, milestoneId: item.id },
            })
        : undefined,
    }),
    payment: (item: PaymentRead) => {
      const waitsFor = items.find((each) => each.contract_milestone_id === item.id);
      return {
        title: item.title,
        subtitle:
          (item.amount && text.money(item.amount.amount, item.amount.currency)) ||
          text.day(item.due_on) ||
          undefined,
        meta: waitsFor && t('projects.milestones.waitsFor', { name: waitsFor.name }),
      };
    },
  };
}
