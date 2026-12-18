import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';

import { quotationsApi, type SectionRead } from '../api/salesApi';
import { createSectionSchema, type SectionValues } from '../schemas/salesSchemas';
import { placed } from '../utils/salesValues';
import { partOf, useBillPositions } from './useBillPositions';
import { AFTER_QUOTATION_CHANGE, quotations, UPDATE, useSectionQuery } from './useSalesQueries';

const EMPTY: SectionValues = { title: '', position: '' };
const toValues = (section: SectionRead): SectionValues => ({
  title: section.title,
  position: String(section.position),
});
const toBody = (values: SectionValues) => ({ title: values.title, ...placed(values.position) });
type Body = ReturnType<typeof toBody>;

/** A new section of a quotation's bill of quantities, which goes last, or one's title and place. */
export function useSectionFormScreen() {
  const { t } = useTranslation();
  const { quotationId = '' } = useLocalSearchParams<{ quotationId: string }>();
  const { form, record, editing, screen } = useRecordForm({
    param: 'sectionId',
    permissions: { create: UPDATE, update: UPDATE },
    useRecord: (id, enabled) => useSectionQuery(quotationId, id, enabled),
    send: {
      create: async (body: Body) =>
        partOf((await quotationsApi.addSection(quotationId, body)).revision.sections),
      update: async (id: string, body: Body & { version: number }) =>
        partOf((await quotationsApi.changeSection(quotationId, id, body)).revision.sections, id),
    },
    refresh: AFTER_QUOTATION_CHANGE,
    schema: createSectionSchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: ['title', 'position'],
    titles: {
      create: 'sales.sections.new',
      update: 'sales.sections.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const count = quotations.useOne(quotationId, editing).data?.revision.sections.length ?? 0;
  const actions = useDeleteAction({
    send: async (id) => {
      await quotationsApi.removeSection(quotationId, id);
    },
    refresh: AFTER_QUOTATION_CHANGE,
    record,
    name: record?.title ?? '',
    message: t('sales.sections.deleteMessage'),
    onDeleted: () => goBack(),
  });
  return {
    screen: { ...screen, actions },
    control: form.control,
    positions: useBillPositions(editing ? count : 0),
  };
}
