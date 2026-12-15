import { Redirect } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppButton, AppText, FormErrorMessage, FormTextField, ScreenContainer } from '@/components';
import { ROUTES } from '@/config/routes';
import { createStyles } from '@/theme';

import { useMfaScreen } from '../hooks/useMfaScreen';

export function MfaScreen() {
  const { t } = useTranslation();
  const styles = useStyles();
  const { missing, control, submit, submitting, formError, expired, backToSignIn } = useMfaScreen();
  if (missing) return <Redirect href={ROUTES.login} />;
  return (
    <ScreenContainer scroll centered>
      <View style={styles.form}>
        <AppText variant="headline" accessibilityRole="header">
          {t('auth.mfa.title')}
        </AppText>
        <AppText tone="secondary">{t('auth.mfa.instructions')}</AppText>
        <FormTextField
          control={control}
          name="code"
          label={t('auth.mfa.code')}
          required
          ltr
          editable={!expired}
          autoCapitalize="characters"
          autoCorrect={false}
          autoComplete="one-time-code"
          textContentType="oneTimeCode"
          returnKeyType="go"
          onSubmitEditing={submit}
        />
        {formError && <FormErrorMessage message={formError} />}
        {!expired && (
          <AppButton label={t('auth.mfa.submit')} onPress={submit} loading={submitting} />
        )}
        <AppButton
          label={t('auth.mfa.back')}
          onPress={backToSignIn}
          variant={expired ? 'primary' : 'tertiary'}
        />
      </View>
    </ScreenContainer>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  form: { gap: spacing.lg, width: '100%', maxWidth: layout.maxFormWidth, alignSelf: 'center' },
}));
