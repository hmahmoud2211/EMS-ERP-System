import type { FieldValues } from 'react-hook-form';

import type { ResourceApi } from '@/api';
import type { AppRoute } from '@/config/routes';
import { type RecordFormOptions, useRecordForm } from '@/hooks/useRecordForm';
import { type StatusRecord, useStatusActions } from '@/hooks/useStatusActions';
import { useLocalizedName } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { MANAGE } from './useCatalogueQueries';

interface SetUpRecord extends StatusRecord {
  name_en: string | null;
  name_ar: string | null;
}

export interface SetUpFormOptions<
  Read extends SetUpRecord,
  Values extends FieldValues,
  Body,
> extends Omit<RecordFormOptions<Read, Values, Body>, 'permissions' | 'onSaved' | 'id'> {
  api: Pick<ResourceApi<unknown, unknown, unknown, unknown>, 'act' | 'remove'>;
  /** The list it belongs to, where a form opened from a link goes back to. */
  list: AppRoute;
}

/** The form of what products choose from: a category, a manufacturer, or a unit, with taking it out
 * of use and deleting it. */
export function useSetUpForm<Read extends SetUpRecord, Values extends FieldValues, Body>({
  api,
  list,
  ...options
}: SetUpFormOptions<Read, Values, Body>) {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const leave = () => goBack(list);
  const { form, record, editing, screen } = useRecordForm<Read, Values, Body>({
    ...options,
    permissions: { create: MANAGE, update: MANAGE },
    onSaved: leave,
  });
  const actions = useStatusActions({
    api,
    refresh: options.refresh[0] ?? [],
    record,
    name: record ? name(record.name_en, record.name_ar) : '',
    allowed: can(MANAGE),
    deletable: true,
    onDeleted: leave,
  });
  return { screen: { ...screen, actions }, control: form.control, record, editing };
}
