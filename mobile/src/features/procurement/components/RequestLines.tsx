import { useTranslation } from 'react-i18next';

import { FormLines } from '@/components';
import { useFormLines } from '@/hooks/useFormLines';
import { joinDetails } from '@/localization';

import { MAX_REQUEST_LINES } from '../constants/procurement';
import { useProcurementText } from '../hooks/useProcurementText';
import type { RequestFieldsProps } from '../hooks/usePurchaseRequestFormScreen';
import type { PurchaseRequestValues, RequestLineValues } from '../schemas/requestSchemas';
import { emptyRequestLine } from '../utils/requestValues';
import { RequestLineFields } from './RequestLineFields';

/** What a purchase request asks for: each line as a row that opens to be written. */
export function RequestLines({
  control,
  setValue,
  newLine,
}: Pick<RequestFieldsProps, 'control' | 'setValue' | 'newLine'>) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const lines = useFormLines<PurchaseRequestValues, RequestLineValues>(control, {
    emptyLine: () => emptyRequestLine(newLine),
    max: MAX_REQUEST_LINES,
    isStarted: ({ product, description }) => product !== null || description !== '',
  });
  return (
    <FormLines
      title={t('procurement.requests.lines')}
      lines={lines}
      describe={(line) => {
        const described = line.kind === 'described';
        const unit = described ? line.unit : line.product?.unit;
        const name = described ? line.description : line.product && text.named(line.product);
        return {
          title: name || t('inventory.lines.noProduct'),
          quantity: unit && line.quantity ? text.quantity(line.quantity, unit) : undefined,
          details: joinDetails([line.note]),
        };
      }}
      renderFields={({ index, line }) => (
        <RequestLineFields
          control={control}
          setValue={setValue}
          index={index}
          line={line}
          seesProducts={newLine === 'product'}
        />
      )}
    />
  );
}
