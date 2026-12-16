import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow } from '@/components';

import type { EmployeeRecordText, EmployeeText } from '../hooks/useDescribeEmployee';

export interface EmployeeRecordCardsProps {
  employee: EmployeeText;
  /** With the full record: the whole placement, and the employment. */
  record?: EmployeeRecordText;
}

/** An employee's contact details and placement, and their employment when the reader may see it. */
export function EmployeeRecordCards({ employee, record }: EmployeeRecordCardsProps) {
  const { t } = useTranslation();
  return (
    <>
      <AppCard title={t('employees.sections.contact')}>
        <DetailRow label={t('employees.fields.email')} value={employee.email} ltr />
        <DetailRow label={t('employees.fields.phone')} value={employee.phone} ltr />
      </AppCard>
      <AppCard title={t('employees.sections.placement')}>
        {record && <DetailRow label={t('employees.fields.branch')} value={record.branch} />}
        <DetailRow label={t('employees.fields.department')} value={employee.department} />
        {record && <DetailRow label={t('employees.fields.team')} value={record.team} />}
        <DetailRow label={t('employees.fields.position')} value={employee.position} />
        {record && <DetailRow label={t('employees.fields.manager')} value={record.manager} />}
        {record && <DetailRow label={t('employees.fields.head')} value={record.head} />}
        {record && <DetailRow label={t('employees.fields.lead')} value={record.lead} />}
      </AppCard>
      {record && (
        <AppCard title={t('employees.sections.employment')}>
          <DetailRow label={t('employees.fields.joinedOn')} value={record.joined} />
          {record.ended && <DetailRow label={t('employees.fields.leftOn')} value={record.ended} />}
          <DetailRow label={t('employees.fields.account')} value={record.account} />
        </AppCard>
      )}
    </>
  );
}
