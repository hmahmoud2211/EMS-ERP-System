import { type QueryKey, useQuery } from '@tanstack/react-query';
import type { TFunction } from 'i18next';
import type { Href } from 'expo-router';
import type { FieldValues, Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import type { z } from 'zod';

import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import type { TranslationKey } from '@/localization';
import { goBack } from '@/navigation/goBack';

import { findPart } from './useProfileQueries';

type Part = { id: string; version: number };

export interface PartFormOptions<Loaded, Read extends Part, Values extends FieldValues, Body> {
  /** The route parameter holding the part's id; absent on `/new`. */
  param: string;
  /** The grant to change this kind of part; null for the user's own. */
  permission: string | null;
  /** The query whose answer has the part, and where in it. */
  query: {
    queryKey: QueryKey;
    queryFn: (context: { signal: AbortSignal }) => Promise<Loaded>;
  };
  parts: (loaded: Loaded) => readonly Read[];
  send: {
    create: (body: Body) => Promise<Read>;
    update: (id: string, body: Body & { version: number }) => Promise<Read>;
  };
  remove: (id: string) => Promise<void>;
  refresh: readonly QueryKey[];
  schema: (t: TFunction) => z.ZodType<Values, Values>;
  empty: Values;
  toValues: (part: Read) => Values;
  toBody: (values: Values) => Body;
  titles: { create: TranslationKey; update: TranslationKey };
  /** For the question before deleting: what it is called, and what that means. */
  nameOf: (part: Read) => string;
  deleteMessage: TranslationKey;
  /** The tab it belongs to, for a form opened from a link. */
  back: Href;
}

/**
 * A form for one part of an HR record, such as a contract: new or edited (`useRecordForm`), and
 * deleted. A part has no page of its own in the API, so it comes out of the list it stands in.
 */
export function usePartForm<Loaded, Read extends Part, Values extends FieldValues, Body>(
  options: PartFormOptions<Loaded, Read, Values, Body>,
) {
  const { t } = useTranslation();
  const { permission, parts, refresh, titles } = options;
  const done = () => goBack(options.back);
  const { form, record, editing, screen } = useRecordForm({
    param: options.param,
    permissions: permission === null ? null : { create: permission, update: permission },
    useRecord: (id, enabled) =>
      useQuery({ ...options.query, enabled, select: (loaded) => findPart(parts(loaded), id) }),
    send: options.send,
    refresh,
    schema: options.schema,
    empty: options.empty,
    toValues: options.toValues,
    toBody: options.toBody,
    apiFields: Object.keys(options.empty) as Path<Values>[],
    titles: { ...titles, created: 'records.done.created', saved: 'records.done.saved' },
    onSaved: done,
  });
  const actions = useDeleteAction({
    send: options.remove,
    refresh,
    record,
    name: record ? options.nameOf(record) : '',
    message: t(options.deleteMessage),
    onDeleted: done,
  });
  return { form, control: form.control, record, editing, screen: { ...screen, actions } };
}
