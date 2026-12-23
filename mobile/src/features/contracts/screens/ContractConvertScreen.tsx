import { useTranslation } from 'react-i18next';

import {
  AppText,
  FormDateField,
  FormRadioGroup,
  FormRecordPicker,
  FormScreen,
  FormTextField,
  NoticeCard,
} from '@/components';
import { OwnerField } from '@/features/crm';

import { useConvertScreen } from '../hooks/useConvertScreen';

/** A new contract, made from an accepted quotation or a won tender, with who is in charge of it
 * and when it runs. The rest of its terms follow on its own form. */
export function ContractConvertScreen() {
  const { t } = useTranslation();
  const { screen, control, source, sources, made, owner, ...props } = useConvertScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{t('contracts.convert.about')}</AppText>
      {sources.length > 1 && (
        <FormRadioGroup
          control={control}
          name="source"
          label={t('contracts.convert.from')}
          options={sources}
        />
      )}
      {source === 'quotation' && props.quotations && (
        <FormRecordPicker
          control={control}
          name="quotation_id"
          label={t('contracts.fields.quotation')}
          source={props.quotations}
          valueLabel={props.quotationLabel}
          required
        />
      )}
      {source === 'tender' && props.tenders && (
        <FormRecordPicker
          control={control}
          name="tender_id"
          label={t('contracts.fields.tender')}
          source={props.tenders}
          valueLabel={props.tenderLabel}
          required
        />
      )}
      {made && (
        <NoticeCard
          title={t('contracts.convert.madeTitle')}
          message={t('contracts.convert.made', { number: made.number })}
          action={{ label: t('contracts.convert.open'), onPress: made.onOpen }}
        />
      )}
      <FormTextField
        control={control}
        name="title"
        label={t('contracts.fields.title')}
        helper={t('contracts.fields.titleHelper')}
      />
      <OwnerField
        control={control}
        name="owner_user_id"
        label={t('contracts.fields.owner')}
        helper={t('contracts.fields.ownerHelper')}
        choice={owner}
      />
      <FormDateField
        control={control}
        name="starts_on"
        label={t('contracts.fields.startsOn')}
        clearable
      />
      <FormDateField
        control={control}
        name="ends_on"
        label={t('contracts.fields.endsOn')}
        clearable
      />
    </FormScreen>
  );
}
