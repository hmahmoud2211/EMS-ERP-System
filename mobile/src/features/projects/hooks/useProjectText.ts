import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import type { Schema } from '@/api';
import { useFormatters, useLocalizedName } from '@/localization';

import type { MemberRead, ProjectPriority } from '../api/projectsApi';
import { PRIORITY_LABELS } from '../constants/projectLooks';

interface Coded {
  code: string;
  name_en: string | null;
  name_ar: string | null;
}

/** How a project reads: names in the user's language, days, amounts, and its progress. */
export function useProjectText() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return useMemo(
    () => ({
      customer: (customer: Schema<'CustomerSummary'> | null) =>
        customer && (name(customer.name_en, customer.name_ar) || customer.number),
      /** A category, a department, or a branch. */
      coded: (record: Coded | null | undefined) =>
        record ? name(record.name_en, record.name_ar) || record.code : null,
      person: ({ employee }: Pick<MemberRead, 'employee'>) =>
        name(employee.full_name_en, employee.full_name_ar) || employee.employee_code,
      day: (value: string | null) => (value ? format.calendarDate(value) : null),
      money: format.money,
      percent: (value: number) => t('projects.percent', { value: format.number(value) }),
      count: (value: number) => format.number(value),
      priority: (priority: ProjectPriority) => t(PRIORITY_LABELS[priority]),
    }),
    [t, format, name],
  );
}
