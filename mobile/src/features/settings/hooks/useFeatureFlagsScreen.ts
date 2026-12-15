import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { type SelectOption, useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';

import { type FeatureFlagRead, type FlagChoice, settingsApi } from '../api/settingsApi';
import type { FlagLevel, FlagModel } from '../components/FeatureFlagGroup';
import { type FlagOption, toFlagChoice, toFlagOption } from '../utils/flagChoices';
import { useFlagTitle } from './useFlagTitle';
import { refreshAfter, settingsKeys, useFeatureFlagsQuery } from './useSettingsQueries';

const MANAGE = 'settings.feature_flags.manage';

interface Choice {
  key: string;
  enabled: FlagChoice;
  /** The deployment's choice rather than the organization's. */
  everywhere: boolean;
}

/**
 * The feature flags (D-074): each follows its default, then the deployment's choice, then the
 * organization's. A manager sets the organization's; an `all` grant also sets the deployment's.
 */
export function useFeatureFlagsScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const flagTitle = useFlagTitle();
  const { can, scopeOf } = usePermissions();
  const allowed = can('settings.view');
  const canManage = can(MANAGE);
  const everywhere = scopeOf(MANAGE) === 'all';
  const query = useFeatureFlagsQuery(allowed);
  const mutation = useStepUpMutation(
    ({ key, enabled, everywhere: all }: Choice) =>
      all ? settingsApi.chooseFlagDefault(key, enabled) : settingsApi.chooseFlag(key, enabled),
    refreshAfter(settingsKeys.featureFlags),
  );

  const onOff = (value: boolean) => t(value ? 'values.on' : 'values.off');
  const options = (inherited: string): SelectOption<FlagOption>[] => [
    { value: 'inherit', label: inherited },
    { value: 'on', label: onOff(true) },
    { value: 'off', label: onOff(false) },
  ];
  const choose = (key: string, all: boolean) => (option: FlagOption) =>
    void mutation.mutateAsync({ key, enabled: toFlagChoice(option), everywhere: all }).then(
      () => toast(t('settings.flags.saved')),
      (error: unknown) => {
        if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
      },
    );
  const level = (flag: FeatureFlagRead, all: boolean): FlagLevel => {
    const inherited = all
      ? t('settings.flags.builtIn', { value: onOff(flag.default) })
      : t('settings.flags.inherit', { value: onOff(flag.deployment ?? flag.default) });
    return {
      value: toFlagOption(all ? flag.deployment : flag.organization),
      options: options(inherited),
      onChange: choose(flag.key, all),
      disabled: !canManage || mutation.isPending,
    };
  };

  const flags: FlagModel[] = (query.data ?? [])
    .map((flag) => ({
      key: flag.key,
      title: flagTitle(flag.key),
      inEffect: onOff(flag.enabled),
      organization: level(flag, false),
      deployment: everywhere ? level(flag, true) : null,
    }))
    .sort((a, b) => a.title.localeCompare(b.title));

  return { title: t('settings.flags.title'), allowed, query, flags };
}
