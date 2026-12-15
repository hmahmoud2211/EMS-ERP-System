import { useMemo } from 'react';

import { type ConditionFact, type DynamicField, factKindOf } from '@/components';
import { departments } from '@/features/organizations';
import { useRecordOption } from '@/hooks/useRecordOption';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import type { FormFieldData } from '../api/formsApi';

/**
 * What a field's conditions may test: the fields before it whose values can be compared. A
 * department is ticked by name, so this is undefined until their names are here; people are too
 * many to tick, so a condition on one is kept but not offered.
 */
export function useFieldFacts(fields: readonly FormFieldData[]): ConditionFact[] | undefined {
  const name = useLocalizedName();
  const toOption = useRecordOption();
  const { can } = usePermissions();
  const named = fields.some((field) => field.type === 'department') && can('organizations.view');
  const list = departments.useAll(named);
  const waiting = named && list.isPending;
  return useMemo(() => {
    if (waiting) return undefined;
    return fields.flatMap((field): ConditionFact[] => {
      const kind = factKindOf(field as DynamicField);
      if (!kind) return [];
      const fact = { name: field.key, label: name(field.label_en, field.label_ar), kind };
      if (field.type === 'select' || field.type === 'radio') {
        const options = field.options.map((option) => ({
          value: option.value,
          label: name(option.label_en, option.label_ar),
        }));
        return [{ ...fact, options }];
      }
      if (field.type !== 'department') return [fact];
      const options = list.data?.map((record) => {
        const { id, label, description } = toOption(record);
        return { value: id, label, description };
      });
      return [{ ...fact, options }];
    });
  }, [waiting, fields, list.data, name, toOption]);
}
