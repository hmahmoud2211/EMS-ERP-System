import { router, useLocalSearchParams } from 'expo-router';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import type { SelectOption } from '@/components';
import { ROUTES } from '@/config/routes';
import { useOwnerChoice } from '@/features/crm';
import { useAcceptedQuotationSource, useQuotationName } from '@/features/sales';
import { useAwardedTenderSource, useTenderName } from '@/features/tenders';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';
import { usePermissions } from '@/permissions';
import { orNull } from '@/validation/fields';

import { type ContractCreate, type ContractRead, contractsApi } from '../api/contractsApi';
import { type ConvertValues, createConvertSchema } from '../schemas/contractSchemas';
import { AFTER_CONTRACT_CHANGE, contracts, CREATE, UPDATE } from './useContractQueries';

const FIELDS: (keyof ConvertValues)[] = [
  'quotation_id',
  'tender_id',
  'title',
  'owner_user_id',
  'starts_on',
  'ends_on',
];

/** One of the two sources, and what isn't left to it. */
function toBody(values: ConvertValues): ContractCreate {
  const source =
    values.source === 'quotation'
      ? { quotation_id: values.quotation_id }
      : { tender_id: values.tender_id };
  return {
    ...source,
    title: orNull(values.title),
    ...(values.owner_user_id === null ? {} : { owner_user_id: values.owner_user_id }),
    starts_on: values.starts_on,
    ends_on: values.ends_on,
  };
}

/**
 * A contract made from an accepted quotation or a won tender (D-130), once: it takes the customer,
 * the value, the tax, the cost, and the payment terms from it. A quotation's or a tender's page
 * names it in the route (`quotationId`, `tenderId`); one already made into a contract says so.
 */
export function useConvertScreen() {
  const { t } = useTranslation();
  const { can, moduleOn } = usePermissions();
  const params = useLocalSearchParams<{ quotationId?: string; tenderId?: string }>();
  const { form, screen } = useRecordForm({
    param: 'contractId',
    permissions: { create: CREATE, update: UPDATE },
    useRecord: contracts.useOne,
    send: {
      create: (body: ContractCreate, headers?: ActionHeaders) => contractsApi.create(body, headers),
      update: contractsApi.update,
    },
    refresh: AFTER_CONTRACT_CHANGE,
    schema: createConvertSchema,
    empty: {
      source: params.tenderId ? 'tender' : 'quotation',
      quotation_id: params.quotationId ?? null,
      tender_id: params.tenderId ?? null,
      title: '',
      owner_user_id: null,
      starts_on: null,
      ends_on: null,
    },
    toValues: () => {
      throw new Error('A contract is changed in its own form.');
    },
    toBody,
    apiFields: FIELDS,
    titles: {
      create: 'contracts.new',
      update: 'contracts.edit',
      created: 'contracts.done.created',
      saved: 'records.done.saved',
    },
    onSaved: (contract: ContractRead) =>
      router.replace({ pathname: ROUTES.customerContract, params: { contractId: contract.id } }),
  });
  const { control } = form;
  const [source, quotationId, tenderId] = useWatch({
    control,
    name: ['source', 'quotation_id', 'tender_id'],
  });
  const sourceId = source === 'quotation' ? quotationId : tenderId;
  const made = contracts.useAll(
    sourceId !== null,
    source === 'quotation' ? { quotation_id: sourceId } : { tender_id: sourceId },
  ).data?.[0];
  // Whoever sees no quotations, or no tenders, picks none: the API would not show them.
  const quotations = moduleOn('sales') && can('sales.view');
  const tenders = moduleOn('tenders') && can('tenders.view');
  const acceptedQuotations = useAcceptedQuotationSource();
  const awardedTenders = useAwardedTenderSource();
  const quotationLabel = useQuotationName(quotations ? (params.quotationId ?? null) : null);
  const tenderLabel = useTenderName(tenders ? (params.tenderId ?? null) : null);
  const sources: SelectOption[] = [
    ...(quotations ? [{ value: 'quotation', label: t('contracts.convert.quotation') }] : []),
    ...(tenders ? [{ value: 'tender', label: t('contracts.convert.tender') }] : []),
  ];
  return {
    // One already made is opened, not made again.
    screen: { ...screen, readOnly: made !== undefined },
    control,
    source,
    sources,
    quotations: quotations ? acceptedQuotations : null,
    quotationLabel,
    tenders: tenders ? awardedTenders : null,
    tenderLabel,
    owner: useOwnerChoice(CREATE, null),
    made: made
      ? {
          number: made.number,
          onOpen: () =>
            router.replace({ pathname: ROUTES.customerContract, params: { contractId: made.id } }),
        }
      : null,
  };
}
