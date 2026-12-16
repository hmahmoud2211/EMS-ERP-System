import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionBar,
  AppButton,
  AppTabs,
  FilterBar,
  RecordPicker,
  ScreenContainer,
} from '@/components';

import { ScheduleAssignmentList, ShiftAssignmentList } from '../components/AssignmentLists';
import { useAssignmentsScreen } from '../hooks/useAssignmentsScreen';

const LISTS = { schedules: ScheduleAssignmentList, shifts: ShiftAssignmentList };

/** Who works what: their schedules, and other shifts for some days. */
export function AssignmentsScreen() {
  const { t } = useTranslation();
  const title = t('attendance.assignments.title');
  const screen = useAssignmentsScreen();
  const { tabs, picker, period, create } = screen;
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  const List = LISTS[screen.view];
  return (
    <ScreenContainer
      title={title}
      footer={
        create && (
          <ActionBar>
            <AppButton {...create} icon="plus" />
          </ActionBar>
        )
      }
    >
      <List
        screen={screen}
        header={
          <>
            <AppTabs {...tabs} />
            {picker && (
              <RecordPicker
                {...picker}
                label={t('attendance.fields.employee')}
                placeholder={t('attendance.allEmployees')}
                clearable
              />
            )}
            <FilterBar {...period} />
          </>
        }
      />
    </ScreenContainer>
  );
}
