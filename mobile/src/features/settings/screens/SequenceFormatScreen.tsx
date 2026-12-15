import { useTranslation } from 'react-i18next';

import { FormScreen, FormSelect, FormTextField } from '@/components';

import { useSequenceFormatScreen } from '../hooks/useSequenceFormatScreen';

/** The prefix, digits, and restart of one kind of document's numbers. */
export function SequenceFormatScreen() {
  const { t } = useTranslation();
  const { control, bySeries, resets, screen } = useSequenceFormatScreen();
  return (
    <FormScreen {...screen}>
      <FormTextField
        control={control}
        name="prefix"
        label={t('settings.sequences.prefix')}
        helper={t(
          bySeries ? 'settings.sequences.prefixSeriesHelper' : 'settings.sequences.prefixHelper',
        )}
        autoCapitalize="characters"
        autoCorrect={false}
        ltr
      />
      <FormTextField
        control={control}
        name="padding"
        label={t('settings.sequences.padding')}
        helper={t('settings.sequences.paddingHelper')}
        keyboardType="number-pad"
        required
        ltr
      />
      <FormSelect
        control={control}
        name="reset_policy"
        label={t('settings.sequences.resets')}
        options={resets}
        required
      />
    </FormScreen>
  );
}
