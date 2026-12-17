import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { uploadedIds } from '@/utils/uploads';
import { orNull } from '@/validation/fields';
import { withRenamedFields } from '@/validation/renameApiFields';
import { filesAs } from '@/validation/uploads';
import { useApiForm } from '@/validation/useApiForm';

import { ordersApi } from '../api/servicesApi';
import { type CompleteValues, createCompleteSchema } from '../schemas/serviceSchemas';
import { AFTER_ORDER_CHANGE, FULFIL, orders } from './useServiceQueries';

interface Completion {
  id: string;
  version: number;
  note: string | null;
  file_ids: string[];
}

/** Saying that an order is done, with what came of it, such as the letter asked for. */
export function useCompleteOrderScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const { orderId = '' } = useLocalSearchParams<{ orderId: string }>();
  const allowed = can(FULFIL);
  const query = orders.useOne(orderId, allowed);
  const order = query.data;
  const complete = useStepUpMutation(
    ({ id, ...body }: Completion, headers) =>
      withRenamedFields(ordersApi.act(id, 'complete', body, headers), filesAs('files')),
    AFTER_ORDER_CHANGE,
  );
  const { form, formError, submitWith, unsaved } = useApiForm<CompleteValues>({
    schema: createCompleteSchema,
    defaultValues: { note: '', files: [] },
    apiFields: ['note', 'files'],
  });
  const save = submitWith(async ({ note, files }) => {
    if (!order) return;
    const { id, version } = order;
    await complete.mutateAsync({ id, version, note: orNull(note), file_ids: uploadedIds(files) });
    toast(t('employeeServices.orders.completed'));
    goBack();
  }, isStepUpCancelled);
  return {
    control: form.control,
    screen: {
      title: t('employeeServices.orders.complete'),
      allowed,
      loading: order ? null : query,
      onSave: () => void save(),
      saveLabel: t('employeeServices.orders.complete'),
      saving: complete.isPending,
      unsaved,
      formError,
    },
  };
}
