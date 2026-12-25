import { useTranslation } from 'react-i18next';

import { AppText, FormScreen, FormTextField } from '@/components';

import { useMatchTolerancesScreen } from '../hooks/useMatchTolerancesScreen';

/** How far a supplier's invoice may differ before somebody has to decide on it. */
export function MatchTolerancesScreen() {
  const { t } = useTranslation();
  const { screen, control, editable } = useMatchTolerancesScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{t('procurement.tolerances.intro')}</AppText>
      <FormTextField
        control={control}
        name="quantity_tolerance_percent"
        label={t('procurement.tolerances.quantity')}
        helper={t('procurement.tolerances.quantityHelper')}
        keyboardType="decimal-pad"
        editable={editable}
        required
        ltr
      />
      <FormTextField
        control={control}
        name="price_tolerance_percent"
        label={t('procurement.tolerances.price')}
        helper={t('procurement.tolerances.priceHelper')}
        keyboardType="decimal-pad"
        editable={editable}
        required
        ltr
      />
    </FormScreen>
  );
}
