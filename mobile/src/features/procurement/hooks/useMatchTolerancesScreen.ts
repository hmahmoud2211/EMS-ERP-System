import { useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { normalDecimal, useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';
import { plainDecimal } from '@/utils/decimals';
import { useApiForm } from '@/validation/useApiForm';

import { procurementSettingsApi } from '../api/invoicesApi';
import { createTolerancesSchema, type TolerancesValues } from '../schemas/invoiceSchema';
import { DECIDE, SEE_INVOICES } from './useProcurementQueries';

const KEY = ['procurement-settings'] as const;
const NONE: TolerancesValues = { quantity_tolerance_percent: '0', price_tolerance_percent: '0' };

/** How far an invoice may differ from the order and what came, and still match (D-171). Whoever
 * decides on exceptions sets it; whoever sees invoices reads it. */
export function useMatchTolerancesScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const allowed = can(SEE_INVOICES);
  const editable = can(DECIDE);
  const query = useQuery({
    queryKey: KEY,
    queryFn: ({ signal }) => procurementSettingsApi.read(signal),
    enabled: allowed,
  });
  const replace = useStepUpMutation(procurementSettingsApi.replace, [KEY]);
  const values = useMemo(
    () =>
      query.data && {
        quantity_tolerance_percent: plainDecimal(query.data.quantity_tolerance_percent),
        price_tolerance_percent: plainDecimal(query.data.price_tolerance_percent),
      },
    [query.data],
  );
  const { form, formError, submitWith, unsaved } = useApiForm<TolerancesValues>({
    schema: createTolerancesSchema,
    defaultValues: NONE,
    values,
    apiFields: ['quantity_tolerance_percent', 'price_tolerance_percent'],
  });
  const save = submitWith(async (input) => {
    await replace.mutateAsync({
      quantity_tolerance_percent: normalDecimal(input.quantity_tolerance_percent),
      price_tolerance_percent: normalDecimal(input.price_tolerance_percent),
    });
    toast(t('procurement.tolerances.saved'));
  }, isStepUpCancelled);
  return {
    control: form.control,
    editable,
    screen: {
      title: t('procurement.tolerances.title'),
      allowed,
      loading: query.data ? null : query,
      readOnly: !editable,
      onSave: () => void save(),
      saving: replace.isPending,
      unsaved,
      formError,
    },
  };
}
