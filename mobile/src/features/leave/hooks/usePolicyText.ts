import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useFormatters, useLocalizedName } from '@/localization';
import { isZeroDecimal } from '@/utils/decimals';

import type { LeavePolicy } from '../api/setUpApi';

interface Rule {
  label: string;
  value: string;
}

/** The words for a policy: whom it is for, from when to when, and each of its rules. */
export function usePolicyText() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return useMemo(() => {
    const step = ({ after_months: after, days }: LeavePolicy['steps'][number]) =>
      after === 0
        ? t('leave.policies.aYear', { days: format.days(days) })
        : t('leave.policies.aYearAfter', { days: format.days(days), months: format.months(after) });
    const carried = (most: string | null, months: number | null) => {
      if (most !== null && isZeroDecimal(most)) return t('leave.policies.carriesNothing');
      const days =
        most === null
          ? t('leave.policies.carriesAll')
          : t('leave.policies.carriesUpTo', { days: format.days(most) });
      return months === null
        ? days
        : t('leave.policies.carriedFor', { days, months: format.months(months) });
    };
    return {
      steps: (policy: LeavePolicy) => policy.steps.map(step),
      place: ({ branch }: LeavePolicy) =>
        branch ? name(branch.name_en, branch.name_ar) : t('leave.policies.everyBranch'),
      period: ({ starts_on: start, ends_on: end }: LeavePolicy) =>
        end === null
          ? t('leave.policies.from', { date: format.calendarDate(start) })
          : t('values.range', { start: format.calendarDate(start), end: format.calendarDate(end) }),
      /** What it says, rule by rule; nothing for one that doesn't apply. */
      rules: (policy: LeavePolicy): Rule[] => {
        const days = (count: number) => format.days(`${count}`);
        const { accrual, document_after_days: document, max_days_per_request: longest } = policy;
        const rules: (Rule | false)[] = [
          accrual !== null && {
            label: t('leave.policies.gives'),
            value: policy.steps.map(step).join('\n'),
          },
          accrual !== null && {
            label: t('leave.policies.accrual'),
            value: t(`leave.policies.accruals.${accrual}`),
          },
          accrual !== null && {
            label: t('leave.policies.carryover'),
            value: carried(policy.carryover_max_days, policy.carryover_expires_after_months),
          },
          policy.notice_days > 0 && {
            label: t('leave.policies.notice'),
            value: days(policy.notice_days),
          },
          policy.backdated_days > 0 && {
            label: t('leave.policies.backdated'),
            value: days(policy.backdated_days),
          },
          longest !== null && { label: t('leave.policies.longest'), value: format.days(longest) },
          policy.available_after_months > 0 && {
            label: t('leave.policies.availableAfter'),
            value: format.months(policy.available_after_months),
          },
          document !== null && { label: t('leave.policies.documentAfter'), value: days(document) },
        ];
        return rules.filter((rule) => rule !== false);
      },
    };
  }, [t, format, name]);
}
