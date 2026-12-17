import type { QueryKey, UseQueryResult } from '@tanstack/react-query';
import type { TFunction } from 'i18next';
import { useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import type { DefaultValues, FieldValues, Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import type { z } from 'zod';

import { useToast } from '@/components';
import type { TranslationKey } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { isStepUpCancelled } from './useStepUp';
import { useStepUpMutation } from './useStepUpMutation';

export interface RecordFormOptions<
  Read extends { version: number },
  Values extends FieldValues,
  Body,
> {
  /** The route parameter holding the edited record's id; absent on `/new`. */
  param: string;
  /** Instead, the id of a record the route doesn't name, such as one of the user's own. */
  id?: string;
  /** The grant to create, and the one to edit (they may be the same); null for a record of the
   * user's own, which needs none. */
  permissions: { create: string; update: string } | null;
  useRecord: (id: string, enabled: boolean) => UseQueryResult<Read>;
  send: {
    create: (body: Body) => Promise<Read>;
    update: (id: string, body: Body & { version: number }) => Promise<Read>;
  };
  /** The keys refreshed after saving, such as the resource's `all`. */
  refresh: readonly QueryKey[];
  schema: (t: TFunction) => z.ZodType<Values, Values>;
  empty: Values;
  toValues: (record: Read) => Values;
  toBody: (values: Values, record: Read | undefined) => Body;
  apiFields: readonly Path<Values>[];
  titles: {
    create: TranslationKey;
    update: TranslationKey;
    created: TranslationKey;
    saved: TranslationKey;
  };
  /** Where to go once saved; by default back, as the list shows the change. */
  onSaved?: (record: Read, created: boolean) => void;
}

/**
 * One record's create-or-edit form (Rule §14): the route says which, the record loads into the
 * fields, and saving sends the fields with the record's version (API_CONVENTIONS §8).
 */
export function useRecordForm<Read extends { version: number }, Values extends FieldValues, Body>(
  options: RecordFormOptions<Read, Values, Body>,
) {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const params = useLocalSearchParams<Record<string, string>>();
  const id = options.id ?? params[options.param] ?? '';
  const editing = id !== '';
  const { permissions } = options;
  const allowed = permissions === null || can(permissions[editing ? 'update' : 'create']);
  const record = options.useRecord(id, editing && allowed);
  const create = useStepUpMutation(options.send.create, options.refresh);
  const update = useStepUpMutation(
    (body: Body & { version: number }) => options.send.update(id, body),
    options.refresh,
  );
  const { toValues } = options;
  const values = useMemo(
    () => (record.data ? toValues(record.data) : undefined),
    [record.data, toValues],
  );
  const { form, formError, submitWith, unsaved } = useApiForm({
    schema: options.schema,
    defaultValues: options.empty as DefaultValues<Values>,
    values,
    apiFields: options.apiFields,
  });
  const onSaved = options.onSaved ?? (() => goBack());
  const save = submitWith(async (input) => {
    const body = options.toBody(input, record.data);
    if (record.data) {
      const saved = await update.mutateAsync({ ...body, version: record.data.version });
      toast(t(options.titles.saved));
      return onSaved(saved, false);
    }
    const created = await create.mutateAsync(body);
    toast(t(options.titles.created));
    onSaved(created, true);
  }, isStepUpCancelled);
  return {
    form,
    record: record.data,
    editing,
    screen: {
      title: t(editing ? options.titles.update : options.titles.create),
      allowed,
      loading: editing && !record.data ? record : null,
      onSave: () => void save(),
      saving: create.isPending || update.isPending,
      unsaved,
      formError,
    },
  };
}
