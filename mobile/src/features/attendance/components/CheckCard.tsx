import { useTranslation } from 'react-i18next';

import {
  AppButton,
  AppCard,
  AppText,
  ChoiceSheet,
  FormErrorMessage,
  QueryState,
  StatusBadge,
} from '@/components';

import { useCheckCard } from '../hooks/useCheckCard';
import { CheckStatus } from './CheckStatus';

/** Checking in and out: where the user stands, today's plan, and the one thing to do next. */
export function CheckCard() {
  const { t } = useTranslation();
  const card = useCheckCard();
  const { state, problem, modes } = card;
  if (card.loading) {
    return (
      <AppCard>
        <QueryState query={card.loading} />
      </AppCard>
    );
  }
  return (
    <AppCard>
      <CheckStatus state={state} day={card.day} today={card.today} progress={card.progress} />
      {state.kept && (
        <StatusBadge label={t('attendance.check.onDevice')} tone="warning" icon="sync" />
      )}
      {card.locationCheck !== 'off' && (
        <AppText variant="caption" tone="secondary">
          {t('attendance.location.purpose')}
        </AppText>
      )}
      {problem && <FormErrorMessage message={problem.message} />}
      {problem?.openSettings && (
        <AppButton
          label={t('attendance.location.openSettings')}
          onPress={card.openSettings}
          variant="tertiary"
        />
      )}
      {state.canCheckOut && (
        <AppButton
          label={t('attendance.check.out')}
          icon="clock-out"
          onPress={card.checkOut}
          loading={card.busy}
        />
      )}
      {state.canCheckIn && (
        <>
          <AppButton
            label={t('attendance.check.in')}
            icon="clock-in"
            variant={state.canCheckOut ? 'secondary' : 'primary'}
            onPress={card.checkIn}
            loading={card.busy}
          />
          <AppButton
            label={t('attendance.check.elsewhere')}
            variant="tertiary"
            onPress={modes.open}
            disabled={card.busy}
          />
        </>
      )}
      {card.forgot && (
        <>
          <AppText tone="secondary">{t('attendance.check.forgot')}</AppText>
          <AppButton
            label={t('attendance.check.inToday')}
            variant="secondary"
            onPress={card.checkIn}
            disabled={card.busy}
          />
        </>
      )}
      <ChoiceSheet
        visible={modes.visible}
        onClose={modes.onClose}
        title={t('attendance.check.elsewhere')}
        choices={modes.choices}
        onChoose={modes.onChoose}
      />
    </AppCard>
  );
}
