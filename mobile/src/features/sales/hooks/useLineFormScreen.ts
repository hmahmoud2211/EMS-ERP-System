import { useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import {
  type LineKind,
  quotationsApi,
  type QuotationRead,
  type SectionRead,
} from '../api/salesApi';
import { createLineSchema, type LineValues } from '../schemas/salesSchemas';
import { emptyLine, type LineBody, toLineBody, toLineValues } from '../utils/salesValues';
import { partOf, useBillPositions } from './useBillPositions';
import { useCatalogueSource, useFillIn } from './useLineProduct';
import { AFTER_QUOTATION_CHANGE, quotations, UPDATE, useLineQuery } from './useSalesQueries';
import { KIND_LABELS, useSalesText } from './useSalesText';

const FIELDS: readonly (keyof LineValues)[] = [
  'section_id',
  'kind',
  'product_id',
  'description',
  'unit',
  'quantity',
  'unit_price',
  'unit_cost',
  'position',
];

/** The lines of a section, such as one that a change of the bill answers with. */
const linesIn = (sections: readonly SectionRead[], sectionId: string) =>
  sections.find(({ id }) => id === sectionId)?.lines ?? [];
const sectionsOf = (quotation: QuotationRead) => quotation.revision.sections;

/** A line of a bill of quantities: what is offered, how much of it at what price, and for whoever
 * sees costs, what it costs. A new one goes last in the section it was added from. */
export function useLineFormScreen() {
  const { t } = useTranslation();
  const text = useSalesText();
  const { can } = usePermissions();
  const { quotationId = '', sectionId = '' } = useLocalSearchParams<{
    quotationId: string;
    sectionId?: string;
  }>();
  const quotation = quotations.useOne(quotationId, can(UPDATE)).data;
  const costs = quotation?.can_see_costs === true;
  const catalogue = useCatalogueSource();
  const { form, record, editing, screen } = useRecordForm({
    param: 'lineId',
    permissions: { create: UPDATE, update: UPDATE },
    useRecord: (id, enabled) => useLineQuery(quotationId, id, enabled),
    send: {
      create: async (body: LineBody) =>
        partOf(
          linesIn(sectionsOf(await quotationsApi.addLine(quotationId, body)), body.section_id),
        ),
      update: async (id: string, body: LineBody & { version: number }) => {
        const sections = sectionsOf(await quotationsApi.changeLine(quotationId, id, body));
        return partOf(linesIn(sections, body.section_id), id);
      },
    },
    refresh: AFTER_QUOTATION_CHANGE,
    schema: createLineSchema,
    empty: useMemo(() => emptyLine(sectionId), [sectionId]),
    toValues: toLineValues,
    toBody: (values) => toLineBody(values, { costs, catalogue: catalogue !== null }),
    apiFields: FIELDS,
    titles: {
      create: 'sales.lines.new',
      update: 'sales.lines.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const fillIn = useFillIn(form);
  const sections = quotation?.revision.sections ?? [];
  const actions = useDeleteAction({
    send: async (id) => {
      await quotationsApi.removeLine(quotationId, id);
    },
    refresh: AFTER_QUOTATION_CHANGE,
    record,
    name: record?.description ?? '',
    message: t('sales.lines.deleteMessage'),
    onDeleted: () => goBack(),
  });
  const siblings = record ? linesIn(sections, record.section_id) : [];
  return {
    screen: { ...screen, actions },
    fields: {
      control: form.control,
      product: catalogue && {
        source: catalogue,
        valueLabel: record?.product ? text.product(record.product) : undefined,
        onChosen: fillIn,
      },
      costs,
      currency: quotation?.revision.currency_code ?? '',
      kinds: (Object.keys(KIND_LABELS) as LineKind[]).map((kind) => ({
        value: kind,
        label: text.kind(kind),
      })),
      // A line may move to another section once it is there.
      sections: editing
        ? sections.map((section) => ({ value: section.id, label: text.section(section) }))
        : null,
      positions: useBillPositions(siblings.length),
    },
  };
}
export type LineFieldsProps = ReturnType<typeof useLineFormScreen>['fields'];
