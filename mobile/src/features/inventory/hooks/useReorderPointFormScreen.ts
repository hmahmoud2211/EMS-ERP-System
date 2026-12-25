import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';

import type { ProductListItem } from '../api/catalogueApi';
import { reorderRulesApi } from '../api/stockControlApi';
import { createReorderSchema, type ReorderValues } from '../schemas/reorderSchema';
import { EMPTY_RULE, type RuleBody, toRuleBody, toRuleValues } from '../utils/reorderValues';
import { AFTER_RULE_CHANGE, MANAGE_WAREHOUSES, reorderRules } from './useStockQueries';
import { itemOf, useStockSources } from './useStockSources';
import { useStockText } from './useStockText';

const FIELDS = Object.keys(EMPTY_RULE) as (keyof ReorderValues)[];

/** When a product is ordered again in a warehouse. Which of both is chosen once. */
export function useReorderPointFormScreen() {
  const { t } = useTranslation();
  const text = useStockText();
  const { products, warehouses } = useStockSources();
  const [chosen, setChosen] = useState<ProductListItem | null>(null);
  const { form, record, editing, screen } = useRecordForm({
    param: 'ruleId',
    permissions: { create: MANAGE_WAREHOUSES, update: MANAGE_WAREHOUSES },
    useRecord: reorderRules.useOne,
    send: {
      create: ({ of, changes }: RuleBody, headers?: ActionHeaders) =>
        reorderRulesApi.create({ ...of, ...changes }, headers),
      update: (id, { changes, version }: RuleBody & { version: number }) =>
        reorderRulesApi.update(id, { ...changes, version }),
    },
    refresh: AFTER_RULE_CHANGE,
    schema: createReorderSchema,
    empty: EMPTY_RULE,
    toValues: toRuleValues,
    toBody: toRuleBody,
    apiFields: FIELDS,
    titles: {
      create: 'inventory.reorder.new',
      update: 'inventory.reorder.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const actions = useDeleteAction({
    send: reorderRulesApi.remove,
    refresh: AFTER_RULE_CHANGE,
    record,
    name: record ? text.named(record.product) : '',
    message: t('inventory.reorder.deleteMessage'),
    onDeleted: () => goBack(ROUTES.reorderPoints),
  });
  const unit = (record?.product ?? chosen)?.unit;
  return {
    screen: { ...screen, actions },
    fields: {
      control: form.control,
      editing,
      products,
      productLabel: record && text.named(record.product),
      onProduct: (option: Parameters<typeof itemOf<ProductListItem>>[0]) =>
        setChosen(itemOf<ProductListItem>(option)),
      warehouses,
      warehouseLabel: record && text.named(record.warehouse),
      unit: unit && text.unit(unit),
    },
  };
}
export type ReorderFieldsProps = ReturnType<typeof useReorderPointFormScreen>['fields'];
