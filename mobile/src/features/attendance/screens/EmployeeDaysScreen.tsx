import { AccessDeniedScreen, ScreenContainer } from '@/components';

import { DayList } from '../components/DayList';
import { useEmployeeDaysScreen } from '../hooks/useEmployeeDaysScreen';

/** One employee's days at work, month by month, and what is planned. */
export function EmployeeDaysScreen() {
  const { allowed, title, days, open } = useEmployeeDaysScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  return (
    <ScreenContainer title={title}>
      <DayList days={days} open={open} />
    </ScreenContainer>
  );
}
