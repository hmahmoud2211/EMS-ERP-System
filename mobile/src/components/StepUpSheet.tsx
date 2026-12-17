import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppButton } from './AppButton';
import { AppText } from './AppText';
import { BottomSheet } from './BottomSheet';
import { FormErrorMessage } from './FormErrorMessage';
import { FormTextField } from './FormTextField';

export type StepUpSecret = { password: string } | { code: string };

export interface StepUpSheetProps {
  visible: boolean;
  /** Offers a code from the authenticator app besides the password. */
  codeAllowed: boolean;
  submitting: boolean;
  /** Translated, such as the API's answer to a wrong password. */
  error: string | null;
  onSubmit: (secret: StepUpSecret) => void;
  onCancel: () => void;
}

/** Asks for the password, or a code, before a sensitive action (SECURITY §3.8). */
export function StepUpSheet({ visible, onCancel, ...form }: StepUpSheetProps) {
  const { t } = useTranslation();
  return (
    <BottomSheet visible={visible} onClose={onCancel} title={t('stepUp.title')}>
      {/* Mounted only while open, so nothing typed outlives the sheet. */}
      {visible ? <StepUpForm {...form} /> : null}
    </BottomSheet>
  );
}

function StepUpForm({
  codeAllowed,
  submitting,
  error,
  onSubmit,
}: Omit<StepUpSheetProps, 'visible' | 'onCancel'>) {
  const { t } = useTranslation();
  const styles = useStyles();
  const [useCode, setUseCode] = useState(false);
  const form = useForm<{ secret: string }>({ defaultValues: { secret: '' } });
  const submit = form.handleSubmit(({ secret }) => {
    if (!secret.trim()) {
      form.setError('secret', { message: t(useCode ? 'stepUp.codeRequired' : 'stepUp.required') });
      return;
    }
    onSubmit(useCode ? { code: secret.trim() } : { password: secret });
  });
  return (
    <View style={styles.body}>
      <AppText tone="secondary">{t(useCode ? 'stepUp.codeMessage' : 'stepUp.message')}</AppText>
      <FormTextField
        key={useCode ? 'code' : 'password'}
        control={form.control}
        name="secret"
        label={t(useCode ? 'stepUp.code' : 'stepUp.password')}
        secureTextEntry={!useCode}
        keyboardType={useCode ? 'number-pad' : 'default'}
        textContentType={useCode ? 'oneTimeCode' : 'password'}
        autoComplete={useCode ? 'one-time-code' : 'current-password'}
        autoCapitalize="none"
        ltr={useCode}
        onSubmitEditing={() => void submit()}
      />
      {error ? <FormErrorMessage message={error} /> : null}
      <AppButton label={t('stepUp.confirm')} onPress={() => void submit()} loading={submitting} />
      {codeAllowed ? (
        <AppButton
          label={t(useCode ? 'stepUp.usePassword' : 'stepUp.useCode')}
          variant="tertiary"
          onPress={() => {
            form.reset();
            setUseCode(!useCode);
          }}
        />
      ) : null}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  body: { gap: spacing.md, paddingHorizontal: spacing.lg, paddingBottom: spacing.lg },
}));
