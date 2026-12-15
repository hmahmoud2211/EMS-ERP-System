import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppCard,
  DetailRow,
  IdentityHeader,
  QueryState,
  ScreenContainer,
} from '@/components';

import { EmployeeStatusBadge } from '../components/EmployeeStatusBadge';
import { EndEmploymentSheet } from '../components/EndEmploymentSheet';
import { useEmployeeScreen } from '../hooks/useEmployeeScreen';

/** An employee: contact and placement, then employment and HR's actions when permitted. */
export function EmployeeScreen() {
  const { t } = useTranslation();
  const screen = useEmployeeScreen();
  const { employee, record, actions } = screen;
  const title = employee?.title ?? t('modules.employees.title');
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  if (!employee) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={screen.query} />
      </ScreenContainer>
    );
  }
  const field = (key: 'email' | 'phone' | 'branch' | 'department' | 'team' | 'position') =>
    t(`employees.fields.${key}`);
  return (
    <ScreenContainer scroll title={title}>
      <IdentityHeader name={employee.title} detail={record?.code ?? employee.email ?? ''}>
        {record && <EmployeeStatusBadge status={record.status} />}
      </IdentityHeader>
      <AppCard title={t('employees.sections.contact')}>
        <DetailRow label={field('email')} value={employee.email} ltr />
        <DetailRow label={field('phone')} value={employee.phone} ltr />
      </AppCard>
      <AppCard title={t('employees.sections.placement')}>
        {record && <DetailRow label={field('branch')} value={record.branch} />}
        <DetailRow label={field('department')} value={employee.department} />
        {record && <DetailRow label={field('team')} value={record.team} />}
        <DetailRow label={field('position')} value={employee.position} />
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
      <ActionList title={t('actions.title')} items={actions.items} />
      {record && actions.end && (
        <EndEmploymentSheet
          name={employee.title}
          joinedOn={record.joinedOn}
          visible={actions.end.visible}
          onClose={actions.end.close}
          onEnd={actions.end.submit}
        />
      )}
    </ScreenContainer>
  );
}
