import type { UseQueryResult } from '@tanstack/react-query';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import type { ConditionFact, SelectOption } from '@/components';
import { branches, departments } from '@/features/organizations';
import { useCurrencyOptions } from '@/features/settings';
import { type NamedRecord, useRecordOption } from '@/hooks/useRecordOption';
import type { TranslationKey } from '@/localization';
import { usePermissions } from '@/permissions';

import { requestTypes, useApprovalCatalogQuery } from './useWorkflowQueries';

const GENERIC_REQUEST = 'approvals.generic_request';
/** Here, refused, or not asked for; a refresh of what is here already doesn't count as waiting. */
const settled = (query: UseQueryResult<unknown>) =>
  !query.isPending || query.fetchStatus === 'idle';

/**
 * What a workflow's steps may test, for one kind of record: the API's catalog, with the names of
 * the branches, departments, and request types that a condition holds by id or code. Undefined
 * until all of them are here, so a stored condition never looks like one that can't be shown.
 */
export function useWorkflowFacts(entityType: string | undefined): ConditionFact[] | undefined {
  const { t, i18n } = useTranslation();
  const { can } = usePermissions();
  const toOption = useRecordOption();
  const known = entityType !== undefined;
  const catalog = useApprovalCatalogQuery(known);
  const places = known && can('organizations.view');
  const branchList = branches.useAll(places);
  const departmentList = departments.useAll(places);
  const typeList = requestTypes.useAll(entityType === GENERIC_REQUEST, {
    entity_type: GENERIC_REQUEST,
  });
  const currencies = useCurrencyOptions(known);
  const ready = [branchList, departmentList, typeList].every(settled);

  return useMemo(() => {
    const type = catalog.data?.entity_types.find((each) => each.entity_type === entityType);
    if (!type || !currencies || !ready) return undefined;
    const name = (key: string, fallback: string) =>
      i18n.exists(key) ? t(key as TranslationKey) : fallback;
    const listed = (records?: readonly NamedRecord[], by: 'id' | 'code' = 'id') =>
      records?.map((record): SelectOption => {
        const { label, description } = toOption(record);
        return { value: record[by], label, description };
      });
    const options: Record<string, SelectOption[] | undefined> = {
      currency_code: currencies,
      requester_branch_id: listed(branchList.data),
      requester_department_id: listed(departmentList.data),
      request_type: listed(typeList.data, 'code'),
    };
    return type.facts.map((fact) => ({
      name: fact.name,
      label: name(`workflows.facts.${fact.name}`, fact.name),
      kind: fact.kind,
      options:
        fact.kind === 'choice'
          ? fact.choices.map((value) => ({
              value,
              label: name(`workflows.choices.${fact.name}.${value}`, value),
            }))
          : options[fact.name],
      currencies: fact.name === 'amount' ? currencies : undefined,
    }));
  }, [
    catalog.data,
    entityType,
    currencies,
    ready,
    branchList.data,
    departmentList.data,
    typeList.data,
    toOption,
    t,
    i18n,
  ]);
}
