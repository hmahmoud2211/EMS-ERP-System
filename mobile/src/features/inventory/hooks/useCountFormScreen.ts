import type { TFunction } from 'i18next';
import { router } from 'expo-router';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { z } from 'zod';

import type { RecordOption } from '@/api';
import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';
import { optionalText, orNull } from '@/validation/fields';
import { withRenamedFields } from '@/validation/renameApiFields';
import { useApiForm } from '@/validation/useApiForm';

import { countsApi } from '../api/stockControlApi';
import { MAX_NOTE } from '../constants/stock';
import { COUNT, counts } from './useStockQueries';
import { useStockSources } from './useStockSources';

const createSchema = (t: TFunction) =>
  z.object({
    warehouse_id: z
      .string()
      .nullable()
      .refine((id) => Boolean(id), t('validation.choose')),
    bins: z.custom<RecordOption[]>(),
    note: optionalText(t, MAX_NOTE),
  });
type NewCountValues = z.infer<ReturnType<typeof createSchema>>;

/** A new count of a whole warehouse, or of some of its bins. */
export function useCountFormScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const sources = useStockSources();
  const begin = useStepUpMutation(
    (values: NewCountValues, headers) =>
      withRenamedFields(
        countsApi.create(
          {
            warehouse_id: values.warehouse_id ?? '',
            location_ids: values.bins.map(({ id }) => id),
            note: orNull(values.note),
          },
          headers,
        ),
        (field) => field.replace(/^location_ids.*$/, 'bins'),
      ),
    [counts.keys.all],
  );
  const { form, formError, submitWith, unsaved } = useApiForm<NewCountValues>({
    schema: createSchema,
    defaultValues: { warehouse_id: null, bins: [], note: '' },
    apiFields: ['warehouse_id', 'bins', 'note'],
  });
  const { control, setValue } = form;
  const warehouseId = useWatch({ control, name: 'warehouse_id' });
  const save = submitWith(async (values) => {
    const { id } = await begin.mutateAsync(values);
    toast(t('inventory.counts.done.begin'));
    router.replace({ pathname: ROUTES.stockCount, params: { countId: id } });
  }, isStepUpCancelled);
  return {
    control,
    warehouses: sources.warehouses,
    warehouseId,
    onWarehouse: () => setValue('bins', []),
    bins: sources.bins(warehouseId),
    screen: {
      title: t('inventory.counts.new'),
      saveLabel: t('inventory.counts.begin'),
      allowed: can(COUNT),
      onSave: () => void save(),
      saving: begin.isPending,
      unsaved,
      formError,
    },
  };
}
