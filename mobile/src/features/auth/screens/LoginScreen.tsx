import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppButton, AppText, FormErrorMessage, FormTextField, ScreenContainer } from '@/components';
import { createStyles } from '@/theme';

import { useLoginScreen } from '../hooks/useLoginScreen';

export function LoginScreen() {
  const { t } = useTranslation();
  const styles = useStyles();
  const { control, submit, submitting, formError, notice } = useLoginScreen();
  return (
    <ScreenContainer scroll centered>
      <View style={styles.form}>
        <AppText variant="headline" accessibilityRole="header">
          {t('auth.login.title')}
        </AppText>
        {notice && <AppText tone="secondary">{notice}</AppText>}
        <FormTextField
          control={control}
          name="identifier"
          label={t('auth.login.identifier')}
          required
          ltr
          autoCapitalize="none"
          autoCorrect={false}
          autoComplete="username"
          textContentType="username"
          returnKeyType="next"
        />
        <FormTextField
          control={control}
          name="password"
          label={t('auth.login.password')}
          required
          secureTextEntry
          autoComplete="current-password"
          textContentType="password"
          returnKeyType="go"
          onSubmitEditing={submit}
        />
        {formError && <FormErrorMessage message={formError} />}
        <AppButton label={t('auth.login.submit')} onPress={submit} loading={submitting} />
      </View>
    </ScreenContainer>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  form: { gap: spacing.lg, width: '100%', maxWidth: layout.maxFormWidth, alignSelf: 'center' },
}));
