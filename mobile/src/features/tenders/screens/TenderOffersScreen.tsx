import { useTranslation } from 'react-i18next';

import { AppText, FormRecordPicker, FormScreen, FormSelect } from '@/components';

import { useOffersScreen } from '../hooks/useOffersScreen';

/** The documents an open tender is handed in with: a technical offer from its own documents, and
 * a quotation to its issuer as the commercial offer. */
export function TenderOffersScreen() {
  const { t } = useTranslation();
  const { screen, control, documents, quotations, quotationLabel } = useOffersScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{t('tenders.offers.about')}</AppText>
      {documents && (
        <FormSelect
          control={control}
          name="technical_link_id"
          label={t('tenders.offers.technical')}
          options={documents}
        />
      )}
      {quotations && (
        <FormRecordPicker
          control={control}
          name="quotation_id"
          label={t('tenders.offers.commercial')}
          source={quotations}
          valueLabel={quotationLabel}
          clearable
        />
      )}
    </FormScreen>
  );
}
