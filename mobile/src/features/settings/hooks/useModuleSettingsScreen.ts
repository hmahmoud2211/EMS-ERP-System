import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { useToast } from '@/components';
import { useConfirm } from '@/hooks/useConfirm';
import { useModuleTitle } from '@/hooks/useModuleTitle';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';

import { type ModuleSettingRead, settingsApi } from '../api/settingsApi';
import { refreshAfter, settingsKeys, useModuleSettingsQuery } from './useSettingsQueries';

export interface ModuleSwitchRow {
  key: string;
  label: string;
  enabled: boolean;
  /** Why it can't be switched, if it can't. */
  description?: string;
  disabled: boolean;
  onValueChange: (enabled: boolean) => void;
}

/**
 * The organization's modules, each switched on or off (MODULE_REGISTRY §3). Platform modules stay
 * on, and a module whose flag is off is unavailable whatever the switch says. Switching off is
 * confirmed; the bootstrap then refreshes, so navigation follows at once.
 */
export function useModuleSettingsScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const confirm = useConfirm();
  const moduleTitle = useModuleTitle();
  const { can } = usePermissions();
  const allowed = can('settings.view');
  const canManage = can('settings.modules.manage');
  const query = useModuleSettingsQuery(allowed);
  const mutation = useStepUpMutation(
    ({ id, enabled }: { id: string; enabled: boolean }) => settingsApi.switchModule(id, enabled),
    refreshAfter(settingsKeys.modules),
  );

  const change = async (module: ModuleSettingRead, enabled: boolean) => {
    const name = moduleTitle(module.module_id);
    const confirmed =
      enabled ||
      (await confirm({
        title: t('settings.modules.switchOffTitle', { module: name }),
        message: t('settings.modules.switchOffMessage'),
        confirmLabel: t('settings.modules.switchOff'),
        destructive: true,
      }));
    if (!confirmed) return;
    await mutation.mutateAsync({ id: module.module_id, enabled }).then(
      () =>
        toast(
          t(enabled ? 'settings.modules.switchedOn' : 'settings.modules.switchedOff', {
            module: name,
          }),
        ),
      (error: unknown) => {
        if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
      },
    );
  };

  const describe = (module: ModuleSettingRead) => {
    if (!module.switchable) return t('settings.modules.alwaysOn');
    if (!module.flag_enabled) return t('settings.modules.flagOff');
    return undefined;
  };

  const rows: ModuleSwitchRow[] = (query.data ?? [])
    .map((module) => ({
      key: module.module_id,
      label: moduleTitle(module.module_id),
      enabled: module.enabled,
      description: describe(module),
      disabled: !canManage || !module.switchable || !module.flag_enabled || mutation.isPending,
      onValueChange: (enabled: boolean) => void change(module, enabled),
    }))
    .sort((a, b) => a.label.localeCompare(b.label));

  return { title: t('settings.modules.title'), allowed, query, rows };
}
