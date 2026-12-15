import { useTranslation } from 'react-i18next';

import {
  AppButton,
  AppCard,
  AppText,
  DetailRow,
  ErrorState,
  LoadingState,
  NoticeCard,
  ScreenContainer,
  StatusBadge,
} from '@/components';

import { MfaSetupCard } from '../components/MfaSetupCard';
import { RecoveryCodesCard } from '../components/RecoveryCodesCard';
import { useTwoStepScreen } from '../hooks/useTwoStepScreen';

export function TwoStepScreen() {
  const { t } = useTranslation();
  const screen = useTwoStepScreen();
  const { status } = screen;
  const content = screen.recoveryCodes ? (
    <RecoveryCodesCard
      codes={screen.recoveryCodes}
      onShare={screen.shareCodes}
      onDone={screen.finishCodes}
    />
  ) : status.isPending ? (
    <LoadingState />
  ) : status.isError ? (
    <ErrorState error={status.error} onRetry={screen.retry} />
  ) : status.data.enabled ? (
    <AppCard>
      <DetailRow label={t('security.mfa.status')}>
        <StatusBadge label={t('security.mfa.on')} tone="success" />
      </DetailRow>
      <DetailRow label={t('security.mfa.codesLeft')} value={screen.codesLeft} />
      <AppButton
        label={t('security.mfa.replace')}
        onPress={screen.replaceCodes}
        loading={screen.replacing}
        variant="secondary"
      />
      <AppButton
        label={t('security.mfa.turnOff')}
        onPress={screen.turnOff}
        loading={screen.turningOff}
        variant="destructive"
      />
    </AppCard>
  ) : (
    <>
      {screen.required && (
        <NoticeCard
          tone="warning"
          title={t('security.mfa.requiredTitle')}
          message={t('security.mfa.requiredMessage')}
        />
      )}
      <MfaSetupCard setup={screen.setup} />
    </>
  );
  return (
    <ScreenContainer scroll title={t('security.mfa.title')}>
      <AppText tone="secondary">{t('security.mfa.intro')}</AppText>
      {content}
    </ScreenContainer>
  );
}
