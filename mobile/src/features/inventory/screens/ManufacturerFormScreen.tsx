import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormScreen, FormTextField } from '@/components';

import { useManufacturerFormScreen } from '../hooks/useManufacturerFormScreen';

/** A new manufacturer, or one: the route says which (`/new` or `/[manufacturerId]`). */
export function ManufacturerFormScreen() {
  const { t } = useTranslation();
  const { screen, control } = useManufacturerFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormTextField
        control={control}
        name="country_code"
        label={t('inventory.manufacturers.country')}
        helper={t('organizations.organizations.countryHelper')}
        autoCapitalize="characters"
        maxLength={2}
        ltr
      />
      <FormTextField
        control={control}
        name="website"
        label={t('inventory.manufacturers.website')}
        keyboardType="url"
        autoCapitalize="none"
        ltr
      />
    </FormScreen>
  );
}
