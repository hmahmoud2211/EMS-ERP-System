import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormSection, FormTextField } from '@/components';

import type { SupplierValues } from '../schemas/supplierSchemas';

/** How to reach a supplier, and where it is. */
export function SupplierReachFields({ control }: { control: Control<SupplierValues> }) {
  const { t } = useTranslation();
  return (
    <FormSection title={t('procurement.suppliers.reach')}>
      <FormTextField
        control={control}
        name="phone"
        label={t('procurement.suppliers.fields.phone')}
        keyboardType="phone-pad"
        ltr
      />
      <FormTextField
        control={control}
        name="email"
        label={t('procurement.suppliers.fields.email')}
        keyboardType="email-address"
        autoCapitalize="none"
        ltr
      />
      <FormTextField
        control={control}
        name="website"
        label={t('procurement.suppliers.fields.website')}
        keyboardType="url"
        autoCapitalize="none"
        ltr
      />
      <FormTextField
        control={control}
        name="address"
        label={t('procurement.suppliers.fields.address')}
        multiline
      />
      <FormTextField control={control} name="city" label={t('procurement.suppliers.fields.city')} />
      <FormTextField
        control={control}
        name="country_code"
        label={t('procurement.suppliers.fields.country')}
        helper={t('organizations.organizations.countryHelper')}
        autoCapitalize="characters"
        maxLength={2}
        ltr
      />
    </FormSection>
  );
}
