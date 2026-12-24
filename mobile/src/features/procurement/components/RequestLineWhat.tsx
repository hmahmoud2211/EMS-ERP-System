import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormTextField } from '@/components';
import { itemOf, usePurchasedSources } from '@/features/inventory';

import { useProcurementText } from '../hooks/useProcurementText';
import type { ChosenProduct, ChosenUnit } from '../schemas/requestSchemas';
import type { RequestLineFieldsProps } from './RequestLineFields';

/** What a line of a purchase request is about. A product brings its unit; what is described says
 * its own. */
export function RequestLineWhat({
  control,
  setValue,
  index,
  line,
}: Omit<RequestLineFieldsProps, 'seesProducts'>) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const sources = usePurchasedSources();
  const at = `lines.${index}` as const;
  if (line.kind === 'product') {
    return (
      <FormRecordPicker
        control={control}
        name={`${at}.product_id`}
        label={t('procurement.requests.line.choose')}
        source={sources.products}
        valueLabel={line.product && text.named(line.product)}
        onChosen={(option) => setValue(`${at}.product`, itemOf<ChosenProduct>(option))}
        required
      />
    );
  }
  return (
    <>
      <FormTextField
        control={control}
        name={`${at}.description`}
        label={t('procurement.requests.line.description')}
        multiline
        required
      />
      <FormRecordPicker
        control={control}
        name={`${at}.unit_id`}
        label={t('procurement.requests.line.unit')}
        source={sources.units}
        valueLabel={line.unit && text.named(line.unit)}
        onChosen={(option) => setValue(`${at}.unit`, itemOf<ChosenUnit>(option))}
        required
      />
    </>
  );
}
