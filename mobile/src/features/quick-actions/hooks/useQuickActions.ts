import { router } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import type { AppIconName } from '@/components';
import { MODULES } from '@/config/modules';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { useToday } from '@/hooks/useToday';
import { canOpenModule, canShowEntry } from '@/permissions';

import { QUICK_ACTIONS, type QuickActionEntry } from '../constants/quickActions';
import { useOwnRecords } from './useOwnRecords';

export interface QuickAction {
  id: string;
  /** Translated. */
  label: string;
  icon: AppIconName;
  tone: QuickActionEntry['tone'];
  open: () => void;
}

/** What the user may start from anywhere: their modules, their permissions, and, for what is
 * about their own work, being an employee. */
export function useQuickActions(): QuickAction[] {
  const { t } = useTranslation();
  const bootstrap = useBootstrapQuery().data;
  const { attendance, leave, timesheets } = useOwnRecords();
  const today = useToday();
  return useMemo(() => {
    if (!bootstrap) return [];
    const own = { attendance, leave, timesheets };
    return QUICK_ACTIONS.filter(({ module, requires }) => {
      const entry = MODULES.find(({ id }) => id === module);
      const opens = entry !== undefined && canOpenModule(entry, bootstrap);
      return opens && canShowEntry(requires, bootstrap, own);
    }).map(({ id, icon, tone, href }) => ({
      id,
      label: t(`nav.quick.${id}`),
      icon,
      tone,
      open: () => router.push(href(today)),
    }));
  }, [bootstrap, attendance, leave, timesheets, today, t]);
}
