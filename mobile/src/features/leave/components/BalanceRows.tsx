import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import {
  AppCard,
  AppText,
  BentoCell,
  BentoGrid,
  KPICard,
  ListGroup,
  ListItem,
  MeterBar,
  SectionHeader,
} from '@/components';
import { ROUTES } from '@/config/routes';
import { useFormatters } from '@/localization';
import { createStyles } from '@/theme';

import type { LeaveBalance, LeaveBalances } from '../api/leaveApi';
import { useBalanceText } from '../hooks/useBalanceText';
import { useLeaveText } from '../hooks/useLeaveText';
import { shareLeft } from '../utils/shareLeft';

export interface BalanceRowsProps {
  account: LeaveBalances;
  /** Whose they are; null for one's own. */
  employeeId: string | null;
}

/** An employee's leave balances of the current leave year, each opening what it is made of, and
 * then the types that aren't counted. */
export function BalanceRows({ account, employeeId }: BalanceRowsProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const format = useFormatters();
  const text = useBalanceText();
  const { type } = useLeaveText();
  const open = (leaveTypeId: string) => () =>
    employeeId === null
      ? router.push({ pathname: ROUTES.ownLeaveBalance, params: { leaveTypeId } })
      : router.push({
          pathname: ROUTES.employeeLeaveBalance,
          params: { employeeId, leaveTypeId },
        });
  if (account.balances.length === 0) {
    return (
      <AppCard title={text.year(account)}>
        <AppText tone="secondary">{t('leave.balances.empty')}</AppText>
      </AppCard>
    );
  }
  const counted = account.balances.filter(({ figures }) => figures !== null);
  const uncounted = account.balances.filter(({ figures }) => figures === null);
  const card = (balance: LeaveBalance) => {
    const notes = text.notes(balance);
    return (
      <KPICard
        label={type(balance.leave_type)}
        icon="beach"
        tone="success"
        value={format.days(balance.figures?.balance ?? '0')}
        detail={t('leave.balances.remaining')}
        note={notes}
        onPress={open(balance.leave_type.id)}
      >
        <MeterBar share={shareLeft(balance)} />
        {notes !== '' && (
          <AppText variant="caption" tone="secondary">
            {notes}
          </AppText>
        )}
      </KPICard>
    );
  };
  return (
    <View style={styles.balances}>
      <SectionHeader title={text.year(account)} />
      <BentoGrid>
        {counted.map((balance) => (
          <BentoCell key={balance.leave_type.id}>{card(balance)}</BentoCell>
        ))}
      </BentoGrid>
      <ListGroup>
        {uncounted.map((balance) => (
          <ListItem
            key={balance.leave_type.id}
            title={type(balance.leave_type)}
            subtitle={text.remaining(balance)}
            meta={text.notes(balance) || undefined}
          />
        ))}
      </ListGroup>
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({ balances: { gap: spacing.md } }));
