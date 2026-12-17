import { useMemo } from 'react';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';
import { type BrandColor, type Branding, createTheme, useTheme } from '@/theme';
import { useApiForm } from '@/validation/useApiForm';

import { settingsApi } from '../api/settingsApi';
import { PREVIEW_MODES } from '../components/BrandPreview';
import {
  BRANDING_FIELDS,
  brandingSchema,
  EMPTY_BRANDING,
  toBrandingBody,
  toBrandingValues,
  toDraftBranding,
} from '../schemas/brandingSchema';
import { refreshAfter, settingsKeys, useBrandingQuery } from './useSettingsQueries';

const COLORS: readonly BrandColor[] = ['primary', 'secondary'];

/** Each colour the theme would drop, and in which appearances (DESIGN_SYSTEM §6). */
function useUnreadable(branding: Branding): string[] {
  const { t } = useTranslation();
  const { direction, script } = useTheme();
  const rejected = PREVIEW_MODES.map(
    (mode) => createTheme({ mode, direction, script, branding }).rejected,
  );
  return COLORS.flatMap((color) => {
    const [light, dark] = rejected.map((colors) => colors.includes(color));
    if (!light && !dark) return [];
    const where = light && dark ? 'inBoth' : light ? 'inLight' : 'inDark';
    return [
      t('settings.branding.unreadable', {
        color: t(`settings.branding.${color}`),
        where: t(`settings.branding.${where}`),
      }),
    ];
  });
}

/**
 * The organization's colours (DESIGN_SYSTEM §6): typed as `#RRGGBB`, previewed in both
 * appearances, then saved; the bootstrap refreshes, so the app takes them on at once.
 */
export function useBrandingScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const allowed = can('settings.view');
  const editable = can('settings.branding.manage');
  const query = useBrandingQuery(allowed);
  const replace = useStepUpMutation(
    settingsApi.replaceBranding,
    refreshAfter(settingsKeys.branding),
  );
  const values = useMemo(
    () => (query.data ? toBrandingValues(query.data) : undefined),
    [query.data],
  );
  const { form, formError, submitWith, unsaved } = useApiForm({
    schema: brandingSchema,
    defaultValues: EMPTY_BRANDING,
    values,
    apiFields: BRANDING_FIELDS,
  });
  const typed = useWatch({ control: form.control });
  const draft = toDraftBranding({ ...EMPTY_BRANDING, ...typed });
  const unreadable = useUnreadable(draft);
  const save = submitWith(async (input) => {
    await replace.mutateAsync(toBrandingBody(input));
    toast(t('settings.branding.saved'));
  }, isStepUpCancelled);
  return {
    control: form.control,
    editable,
    draft,
    unreadable,
    screen: {
      title: t('settings.branding.title'),
      allowed,
      loading: query.data ? null : query,
      readOnly: !editable,
      onSave: () => void save(),
      saving: replace.isPending,
      unsaved,
      formError,
    },
  };
}
