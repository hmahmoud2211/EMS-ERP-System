import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormScreen, FormSection, FormSelect, FormTextField } from '@/components';

import { CodeAndNames } from '../components/CodeAndNames';
import { useOrganizationFormScreen } from '../hooks/useOrganizationFormScreen';

/** A new organization, or an organization's details: `/new` or `/[organizationId]/edit`. */
export function OrganizationFormScreen() {
  const { t } = useTranslation();
  const { control, editing, parents, parentLabel, months, languages, ...screen } =
    useOrganizationFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames
        control={control}
        english="legal_name_en"
        arabic="legal_name_ar"
        labels={{
          english: t('organizations.organizations.legalNameEn'),
          arabic: t('organizations.organizations.legalNameAr'),
        }}
      />
      <FormTextField
        control={control}
        name="trade_name_en"
        label={t('organizations.organizations.tradeNameEn')}
        ltr
      />
      <FormTextField
        control={control}
        name="trade_name_ar"
        label={t('organizations.organizations.tradeNameAr')}
      />
      <FormSection title={t('organizations.organizations.registration')}>
        <FormTextField
          control={control}
          name="tax_registration_no"
          label={t('organizations.organizations.taxNo')}
          ltr
        />
        <FormTextField
          control={control}
          name="commercial_registration_no"
          label={t('organizations.organizations.commercialNo')}
          ltr
        />
      </FormSection>
      <FormSection title={t('organizations.organizations.settings')}>
        <FormTextField
          control={control}
          name="country_code"
          label={t('organizations.organizations.country')}
          helper={t('organizations.organizations.countryHelper')}
          required
          autoCapitalize="characters"
          maxLength={2}
          ltr
        />
        {!editing && (
          <FormTextField
            control={control}
            name="base_currency_code"
            label={t('organizations.organizations.currency')}
            helper={t('organizations.organizations.currencyHelper')}
            required
            autoCapitalize="characters"
            maxLength={3}
            ltr
          />
        )}
        <FormTextField
          control={control}
          name="timezone"
          label={t('organizations.organizations.timeZone')}
          helper={t('organizations.organizations.timeZoneHelper')}
          required
          autoCapitalize="none"
          autoComplete="off"
          ltr
        />
        <FormSelect
          control={control}
          name="default_locale"
          label={t('organizations.organizations.language')}
          options={languages}
        />
        <FormSelect
          control={control}
          name="fiscal_year_start_month"
          label={t('organizations.organizations.fiscalStart')}
          options={months}
        />
        <FormRecordPicker
          control={control}
          name="parent_organization_id"
          label={t('organizations.organizations.parent')}
          source={parents}
          valueLabel={parentLabel}
          clearable
        />
      </FormSection>
    </FormScreen>
  );
}
