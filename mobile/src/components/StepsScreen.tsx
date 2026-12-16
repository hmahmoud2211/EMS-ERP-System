import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AccessDeniedScreen } from './AccessDeniedScreen';
import { ActionBar } from './ActionBar';
import { AppButton } from './AppButton';
import { FormErrorMessage } from './FormErrorMessage';
import { ProgressIndicator } from './ProgressIndicator';
import { ScreenContainer } from './ScreenContainer';

export interface FormStep {
  key: string;
  /** Translated: what the step is about. */
  title: string;
  /** The step's fields. */
  content: ReactNode;
}

export interface StepsScreenProps {
  /** Translated, such as "New employee". */
  title: string;
  /** The user's grant for the form; without it the screen says so and sends nothing. */
  allowed: boolean;
  steps: readonly FormStep[];
  /** The step in view, counted from 0. */
  current: number;
  onBack: () => void;
  /** Checks the step and goes on, or on the last one sends them all. */
  onNext: () => void;
  /** Translated: what the last step's button does, such as "Create". */
  finishLabel: string;
  sending: boolean;
  /** The API's error that names no field (API_CONVENTIONS §7). */
  formError?: string | null;
}

/**
 * A long form in steps, sent as one (Rule §14): where it stands, the step's fields, then Back and
 * Next. Every step stays mounted, so going back loses nothing, files on their way included.
 */
export function StepsScreen({
  title,
  allowed,
  steps,
  current,
  onBack,
  onNext,
  finishLabel,
  sending,
  formError,
}: StepsScreenProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  const last = current === steps.length - 1;
  return (
    <ScreenContainer
      scroll
      scrollKey={current}
      title={title}
      footer={
        <ActionBar>
          {current > 0 && (
            <AppButton
              label={t('actions.back')}
              onPress={onBack}
              variant="secondary"
              disabled={sending}
            />
          )}
          <AppButton
            label={last ? finishLabel : t('actions.next')}
            onPress={onNext}
            loading={sending}
          />
        </ActionBar>
      }
    >
      <ProgressIndicator
        step={current + 1}
        count={steps.length}
        title={steps[current]?.title ?? ''}
      />
      {steps.map((step, index) => (
        <View key={step.key} style={index === current ? styles.step : styles.waiting}>
          {step.content}
        </View>
      ))}
      {formError ? <FormErrorMessage message={formError} /> : null}
    </ScreenContainer>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  step: { gap: spacing.lg },
  // Out of sight and of the screen reader's reach, with what was entered kept.
  waiting: { display: 'none' },
}));
