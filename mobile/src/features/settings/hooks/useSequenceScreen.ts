import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { type AppRoute, ROUTES } from '@/config/routes';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { useDocumentTypeTitle } from './useDocumentTypeTitle';
import { useSequenceQuery } from './useSettingsQueries';

/** One kind of document's numbers: their format, and the next one of each series. */
export function useSequenceScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const typeTitle = useDocumentTypeTitle();
  const { can } = usePermissions();
  const { documentType = '' } = useLocalSearchParams<{ documentType: string }>();
  const allowed = can('settings.view');
  const query = useSequenceQuery(documentType, allowed);
  const sequence = query.data;
  const open = (pathname: AppRoute) => () => router.push({ pathname, params: { documentType } });
  const actions: ActionItem[] = can('settings.sequences.manage')
    ? [
        {
          key: 'edit',
          label: t('settings.sequences.edit'),
          icon: 'pencil-outline',
          onPress: open(ROUTES.editDocumentSequence),
        },
        {
          key: 'next',
          label: t('settings.sequences.setNext'),
          icon: 'counter',
          onPress: open(ROUTES.nextDocumentNumber),
        },
      ]
    : [];
  return {
    title: typeTitle(documentType),
    allowed,
    query,
    actions,
    sequence: sequence && {
      prefix: sequence.prefix,
      padding: format.number(sequence.padding),
      reset: t(`settings.sequences.reset.${sequence.reset_policy}`),
      preview: sequence.preview,
      gapless: sequence.gapless,
      bySeries: sequence.by_series,
      customized: sequence.customized,
      series: sequence.series,
    },
  };
}
