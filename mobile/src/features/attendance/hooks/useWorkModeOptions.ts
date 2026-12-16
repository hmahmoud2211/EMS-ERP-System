import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import type { SelectOption } from '@/components';

import type { WorkMode } from '../api/attendanceApi';
import { WORK_MODES } from '../constants/looks';

/** In the office, at a site, or remotely. */
export function useWorkModeOptions(): SelectOption<WorkMode>[] {
  const { t } = useTranslation();
  return useMemo(
    () =>
      (Object.keys(WORK_MODES) as WorkMode[]).map((mode) => ({
        value: mode,
        label: t(`attendance.modes.${mode}`),
        icon: WORK_MODES[mode],
      })),
    [t],
  );
}
