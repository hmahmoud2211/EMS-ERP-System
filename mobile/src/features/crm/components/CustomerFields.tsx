import { useTranslation } from 'react-i18next';

import {
  FormRadioGroup,
  FormRecordPicker,
  FormSection,
  FormSelect,
  FormTextField,
} from '@/components';

import type { CustomerFieldsProps } from '../hooks/useCustomerFormScreen';
import { OwnerField } from './OwnerField';

type FieldLabel =
  | 'kind'
  | 'segment'
  | 'owner'
  | 'phone'
  | 'email'
  | 'website'
  | 'address'
  | 'city'
  | 'country'
  | 'taxNo'
  | 'commercialNo'
  | 'currency'
  | 'notes';

/** Who a customer is, how to reach it, and what goes on its papers. */
export function CustomerFields({ control, ...props }: CustomerFieldsProps) {
  const { t } = useTranslation();
  const label = (field: FieldLabel) => t(`crm.customers.fields.${field}`);
  return (
    <>
      <FormSection>
        <FormRadioGroup control={control} name="kind" label={label('kind')} options={props.kinds} />
        <FormTextField control={control} name="name_en" label={t('records.fields.nameEn')} />
        <FormTextField control={control} name="name_ar" label={t('records.fields.nameAr')} />
        <FormRecordPicker
          control={control}
          name="segment_id"
          label={label('segment')}
          source={props.segments}
          valueLabel={props.segmentLabel}
          clearable
        />
        <OwnerField
          control={control}
          name="owner_user_id"
          label={label('owner')}
          helper={t('crm.ownerHelper')}
          choice={props.owner}
        />
      </FormSection>
      <FormSection title={t('crm.customers.reach')}>
        <FormTextField
          control={control}
          name="phone"
          label={label('phone')}
          keyboardType="phone-pad"
          ltr
        />
        <FormTextField
          control={control}
          name="email"
          label={label('email')}
          keyboardType="email-address"
          autoCapitalize="none"
          ltr
        />
        <FormTextField
          control={control}
          name="website"
          label={label('website')}
          keyboardType="url"
          autoCapitalize="none"
          ltr
        />
        <FormTextField control={control} name="address" label={label('address')} multiline />
        <FormTextField control={control} name="city" label={label('city')} />
        <FormTextField
          control={control}
          name="country_code"
          label={label('country')}
          helper={t('organizations.organizations.countryHelper')}
          autoCapitalize="characters"
          maxLength={2}
          ltr
        />
      </FormSection>
      <FormSection title={t('crm.customers.papers')}>
        <FormTextField control={control} name="tax_registration_no" label={label('taxNo')} ltr />
        <FormTextField
          control={control}
          name="commercial_registration_no"
          label={label('commercialNo')}
          ltr
        />
        <FormSelect
          control={control}
          name="currency_code"
          label={label('currency')}
          options={props.currencies}
        />
        <FormTextField control={control} name="notes" label={label('notes')} multiline />
      </FormSection>
    </>
  );
}
