import { useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { type SelectOption, useToast } from '@/components';
import { useRecordLinks } from '@/features/documents';
import { useQuotationSource } from '@/features/sales';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { type TenderRead, tendersApi, type TenderUpdate } from '../api/tendersApi';
import { type OffersValues, offersSchema } from '../schemas/tenderSchemas';
import { AFTER_TENDER_CHANGE, TENDER, tenders, UPDATE } from './useTenderQueries';

const FIELDS = ['quotation_id', 'technical_link_id'] as const;
const schema = () => offersSchema;

const toValues = (tender: TenderRead): OffersValues => ({
  quotation_id: tender.quotation_id,
  technical_link_id: tender.technical_link_id ?? '',
});

/**
 * Chooses the offers an open tender is handed in with (D-129): one of its own documents as the
 * technical offer, and a quotation to its issuer as the commercial one. Submitting checks them.
 */
export function useOffersScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const { tenderId = '' } = useLocalSearchParams<{ tenderId: string }>();
  const allowed = can(UPDATE);
  const query = tenders.useOne(tenderId, allowed);
  const tender = query.data;
  const links = useRecordLinks(TENDER, tenderId);
  const mutation = useStepUpMutation(
    (body: TenderUpdate) => tendersApi.update(tenderId, body),
    AFTER_TENDER_CHANGE,
  );
  const { form, formError, submitWith, unsaved } = useApiForm<OffersValues>({
    schema,
    defaultValues: { quotation_id: null, technical_link_id: '' },
    values: useMemo(() => (tender ? toValues(tender) : undefined), [tender]),
    apiFields: FIELDS,
  });
  const save = submitWith(async (values) => {
    if (!tender) return;
    await mutation.mutateAsync({
      version: tender.version,
      quotation_id: values.quotation_id,
      technical_link_id: values.technical_link_id || null,
    });
    toast(t('records.done.saved'));
    goBack();
  }, isStepUpCancelled);
  const quotations = useQuotationSource(tender?.customer.id ?? '');
  const none = t('tenders.offers.none');
  const documents = useMemo(
    (): SelectOption[] => [
      { value: '', label: none },
      ...(links.data ?? []).map(({ id, document }) => ({ value: id, label: document.title })),
    ],
    [links.data, none],
  );
  const offer = tender?.commercial_offer;
  return {
    screen: {
      title: t('tenders.offers.title'),
      allowed: allowed && tender?.can_update !== false,
      loading: tender ? null : query,
      // Handed in, they are what the issuer has.
      readOnly: tender !== undefined && tender.status !== 'open',
      onSave: () => void save(),
      saving: mutation.isPending,
      unsaved,
      formError,
    },
    control: form.control,
    // One of its documents; none to choose while the user sees no documents.
    documents: tender?.needs_technical_offer || tender?.technical_link_id ? documents : null,
    // Whoever sees no quotations picks none: the API would not show them.
    quotations: (tender?.needs_commercial_offer || offer) && can('sales.view') ? quotations : null,
    quotationLabel: offer ? `${offer.number} · ${offer.title}` : null,
  };
}
