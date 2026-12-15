import { useTranslation } from 'react-i18next';

import { FormScreen, FormSection, FormSwitch, FormTextField, NoticeCard } from '@/components';
import type { TranslationKey } from '@/localization';

import type { PasswordPolicyValues } from '../schemas/passwordPolicySchema';
import { usePasswordPolicyScreen } from '../hooks/usePasswordPolicyScreen';

type NumberName =
  'min_length' | 'history_count' | 'max_age_days' | 'lockout_threshold' | 'lockout_minutes';
type SwitchName = Exclude<keyof PasswordPolicyValues, NumberName>;

/** The organization's password and sign-in rules (SECURITY §3.1). */
export function PasswordPolicyScreen() {
  const { t } = useTranslation();
  const { control, editable, customized, screen } = usePasswordPolicyScreen();
  const number = (name: NumberName, label: TranslationKey, helper?: TranslationKey) => (
    <FormTextField
      control={control}
      name={name}
      label={t(label)}
      helper={helper && t(helper)}
      required={name !== 'max_age_days'}
      keyboardType="number-pad"
      editable={editable}
      ltr
    />
  );
  const toggle = (name: SwitchName, label: TranslationKey, description?: TranslationKey) => (
    <FormSwitch
      control={control}
      name={name}
      label={t(label)}
      description={description && t(description)}
      disabled={!editable}
    />
  );
  return (
    <FormScreen {...screen}>
      {!customized && (
        <NoticeCard
          title={t('settings.policy.defaults')}
          message={t('settings.policy.defaultsMessage')}
        />
      )}
      <FormSection title={t('settings.policy.passwords')}>
        {number('min_length', 'settings.policy.minLength', 'settings.policy.minLengthHelper')}
        {toggle('require_upper', 'settings.policy.requireUpper')}
        {toggle('require_lower', 'settings.policy.requireLower')}
        {toggle('require_digit', 'settings.policy.requireDigit')}
        {toggle('require_symbol', 'settings.policy.requireSymbol')}
        {number('history_count', 'settings.policy.historyCount')}
        {number('max_age_days', 'settings.policy.maxAgeDays', 'settings.policy.maxAgeDaysHelper')}
      </FormSection>
      <FormSection title={t('settings.policy.signIn')}>
        {number('lockout_threshold', 'settings.policy.lockoutThreshold')}
        {number('lockout_minutes', 'settings.policy.lockoutMinutes')}
        {toggle('mfa_required', 'settings.policy.mfaRequired', 'settings.policy.mfaRequiredHelper')}
      </FormSection>
    </FormScreen>
  );
}
