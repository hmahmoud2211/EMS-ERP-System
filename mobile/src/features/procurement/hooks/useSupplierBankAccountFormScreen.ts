import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';
import {
  type BankDetailsValues,
  createBankDetailsSchema,
  EMPTY_BANK_DETAILS,
  toBankDetailsBody,
} from '@/validation/bankDetails';
import { useApiForm } from '@/validation/useApiForm';

import { supplierBankAccountsApi } from '../api/suppliersApi';
import { bankAccounts, MANAGE_BANK_DETAILS, suppliers } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';

const FIELDS = Object.keys(EMPTY_BANK_DETAILS) as (keyof BankDetailsValues)[];

/** Asks for a supplier to be paid to an account, a first one or in place of another. Somebody else
 * approves it, and it never changes: another number is another account. */
export function useSupplierBankAccountFormScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const text = useProcurementText();
  const { supplierId = '', replacesId } = useLocalSearchParams<{
    supplierId: string;
    replacesId?: string;
  }>();
  const allowed = usePermissions().can(MANAGE_BANK_DETAILS);
  const supplier = suppliers.useOne(supplierId, allowed).data;
  const mutation = useStepUpMutation(supplierBankAccountsApi.create, [bankAccounts.keys.all]);
  const { form, formError, submitWith, unsaved } = useApiForm<BankDetailsValues>({
    schema: createBankDetailsSchema,
    defaultValues: EMPTY_BANK_DETAILS,
    apiFields: FIELDS,
  });
  const save = submitWith(async (values) => {
    const { id } = await mutation.mutateAsync({
      ...toBankDetailsBody(values),
      supplier_id: supplierId,
      replaces_id: replacesId ?? null,
    });
    toast(t('procurement.bank.asked'));
    router.replace({ pathname: ROUTES.supplierBankAccount, params: { bankAccountId: id } });
  }, isStepUpCancelled);
  return {
    screen: {
      title: t('procurement.bank.new'),
      allowed: allowed && supplierId !== '',
      onSave: () => void save(),
      saveLabel: t('procurement.bank.save'),
      saving: mutation.isPending,
      unsaved,
      formError,
    },
    control: form.control,
    supplier: supplier && text.named(supplier),
    replacing: replacesId !== undefined,
  };
}
