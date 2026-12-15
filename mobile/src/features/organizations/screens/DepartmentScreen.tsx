import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppCard,
  DetailRow,
  QueryState,
  RecordStatusRow,
  ScreenContainer,
} from '@/components';

import { useDepartmentScreen } from '../hooks/useDepartmentScreen';

/** A department: its names, where it sits, then its teams and what may be done to it. */
export function DepartmentScreen() {
  const { t } = useTranslation();
  const screen = useDepartmentScreen();
  const { department } = screen;
  const title = department?.title ?? t('organizations.departments.title');
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  if (!department) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={screen.query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <AppCard>
        <DetailRow label={t('records.fields.code')} value={department.code} ltr />
        <DetailRow label={t('records.fields.nameEn')} value={department.nameEn} ltr />
        <DetailRow label={t('records.fields.nameAr')} value={department.nameAr} />
        <DetailRow label={t('organizations.departments.branch')} value={department.branch} />
        <DetailRow label={t('organizations.departments.parent')} value={department.parent} />
        <DetailRow
          label={t('organizations.departments.costCenter')}
          value={department.costCenter}
        />
        <RecordStatusRow inactive={department.inactive} />
      </AppCard>
      <ActionList title={t('actions.title')} items={department.actions} />
    </ScreenContainer>
  );
}
