import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormScreen, FormSection, FormSwitch } from '@/components';

import { CountingFields } from '../components/CountingFields';
import { CountingRows } from '../components/CountingRows';
import { useLeaveTypeFormScreen } from '../hooks/useLeaveTypeFormScreen';

/** A kind of leave: its names, whether it is paid, and how its days count. */
export function LeaveTypeFormScreen() {
  const { t } = useTranslation();
  const { screen, control, fixed, alsoDeducts, hasBalance, deductible } = useLeaveTypeFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormSwitch
        control={control}
        name="is_paid"
        label={t('leave.types.paid')}
        description={t('leave.types.paidHelper')}
      />
      <FormSwitch
        control={control}
        name="allows_half_days"
        label={t('leave.types.halfDays')}
        description={t('leave.types.halfDaysHelper')}
      />
      <FormSection title={t('leave.types.counting')}>
        {fixed ? (
          <CountingRows type={fixed} alsoDeducts={alsoDeducts} />
        ) : (
          <CountingFields control={control} hasBalance={hasBalance} deductible={deductible} />
        )}
      </FormSection>
    </FormScreen>
  );
}
