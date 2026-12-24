import { useState } from 'react';
import { router } from 'expo-router';
import { useFormState, useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { normalDecimal, useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { joinDetails } from '@/localization';
import { isZeroDecimal } from '@/utils/decimals';
import { orNull } from '@/validation/fields';
import { withRenamedFields } from '@/validation/renameApiFields';
import { useApiForm } from '@/validation/useApiForm';

import { type OperationRead, recordOperation, type StockReturn } from '../api/stockApi';
import { createReturnSchema, type ReturnValues } from '../schemas/returnSchema';
import { outstandingOf } from '../utils/returns';
import { AFTER_STOCK_CHANGE } from './useStockQueries';
import { useStockSources } from './useStockSources';
import { useStockText } from './useStockText';

const comesBack = ({ quantity }: { quantity: string }) =>
  quantity.trim() !== '' && !isZeroDecimal(quantity);

/** Only what comes back is sent, so the API counts the lines differently. */
function lineField(values: ReturnValues) {
  const sent = values.lines.flatMap((line, index) => (comesBack(line) ? [index] : []));
  return (field: string) =>
    field
      .replace(/^lines\.(\d+)/, (_, at: string) => `lines.${sent[Number(at)] ?? at}`)
      .replace(/^(lines\.\d+)\.location_id$/, 'location_id')
      .replace(/^(lines\.\d+)\.move_id$/, '$1.quantity');
}

/** Taking back what an issue gave out, all of it or a part, into one bin. */
export function useReturnForm(issue: OperationRead) {
  const { t } = useTranslation();
  const toast = useToast();
  const text = useStockText();
  const sources = useStockSources();
  const [out] = useState(() => outstandingOf(issue.moves));
  const give = useStepUpMutation((values: ReturnValues, headers) => {
    const body: StockReturn = {
      warehouse_id: values.warehouse_id ?? '',
      note: orNull(values.note),
      lines: values.lines.filter(comesBack).map(({ move_id, quantity }) => ({
        move_id,
        quantity: normalDecimal(quantity),
        location_id: values.location_id ?? '',
      })),
    };
    return withRenamedFields(
      recordOperation({ path: '/stock-returns', body }, headers),
      lineField(values),
    );
  }, AFTER_STOCK_CHANGE);
  const { form, formError, submitWith, unsaved } = useApiForm<ReturnValues>({
    schema: createReturnSchema,
    defaultValues: {
      warehouse_id: issue.warehouse.id,
      location_id: null,
      note: '',
      lines: out.map(({ move, outstanding }) => ({
        move_id: move.id,
        decimals: move.product.unit.decimal_places,
        outstanding,
        quantity: '',
      })),
    },
    apiFields: [
      ...(['warehouse_id', 'location_id', 'note'] as const),
      ...out.map((_, index) => `lines.${index}.quantity` as const),
    ],
  });
  const { control, setValue } = form;
  const warehouseId = useWatch({ control, name: 'warehouse_id' });
  const { errors } = useFormState({ control, name: 'lines' });
  const save = submitWith(async (values) => {
    const operation = await give.mutateAsync(values);
    toast(t('inventory.returns.done'));
    router.replace({ pathname: ROUTES.stockOperation, params: { operationId: operation.id } });
  }, isStepUpCancelled);
  return {
    control,
    warehouses: sources.warehouses,
    warehouseId,
    warehouseLabel: text.named(issue.warehouse),
    bins: sources.bins(warehouseId),
    onWarehouse: () => setValue('location_id', null),
    lines: out.map(({ move, outstanding }, index) => ({
      key: move.id,
      name: `lines.${index}.quantity` as const,
      label: joinDetails([
        text.named(move.product),
        text.label(move.lot?.number, move.serial?.number),
      ]),
      helper: t('inventory.returns.left', {
        quantity: text.quantity(outstanding, move.product.unit),
      }),
      all: () =>
        setValue(`lines.${index}.quantity`, outstanding, {
          shouldDirty: true,
          shouldValidate: true,
        }),
    })),
    linesError: errors.lines?.root?.message ?? errors.lines?.message,
    screen: { onSave: () => void save(), saving: give.isPending, unsaved, formError },
  };
}
