import { useTranslation } from 'react-i18next';

import { AppText, DetailRow, FormScreen, FormTextField } from '@/components';

import { useNextNumberScreen } from '../hooks/useNextNumberScreen';

/** Sets the next number of one kind of document, in the current period. */
export function NextNumberScreen() {
  const { t } = useTranslation();
  const { control, bySeries, current, screen } = useNextNumberScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{t('settings.sequences.setNextIntro')}</AppText>
      {current && <DetailRow label={t('settings.sequences.nextNumber')} value={current} ltr />}
      {bySeries && (
        <FormTextField
          control={control}
          name="series"
          label={t('settings.sequences.seriesCode')}
          helper={t('settings.sequences.seriesHelper')}
          autoCapitalize="characters"
          autoCorrect={false}
          required
          ltr
        />
      )}
      <FormTextField
        control={control}
        name="next_number"
        label={t('settings.sequences.newNext')}
        helper={t('settings.sequences.newNextHelper')}
        keyboardType="number-pad"
        required
        ltr
      />
    </FormScreen>
  );
}
