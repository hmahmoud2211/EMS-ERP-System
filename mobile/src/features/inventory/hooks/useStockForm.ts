import type { QueryKey } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import type { TranslationKey } from '@/localization';
import { usePermissions } from '@/permissions';
import { withRenamedFields } from '@/validation/renameApiFields';
import { useApiForm } from '@/validation/useApiForm';

import { createStockSchema, type StockFormKind, type StockValues } from '../schemas/stockSchema';
import { STOCK_API_NAMES, stockField } from '../utils/stockFields';
import { SEE_COSTS } from './useStockQueries';

export interface StockFormOptions<Saved> {
  kind: StockFormKind;
  permission: string;
  title: TranslationKey;
  /** What Save does here, such as "Receive". */
  saveLabel: TranslationKey;
  /** What the form starts with. */
  start: StockValues;
  send: (values: StockValues, headers: ActionHeaders) => Promise<Saved>;
  /** The form's field for one that this API names otherwise, before a line's own are looked up. */
  rename?: (field: string) => string;
  refresh: readonly QueryKey[];
  done: TranslationKey;
  onSaved: (saved: Saved) => void;
}

const asItIs = (field: string) => field;

/** A form that moves, adjusts, reserves, or counts stock: recorded once, however often it is sent
 * (API_CONVENTIONS §9), and with what the API finds wrong on the line it is about. */
export function useStockForm<Saved>(options: StockFormOptions<Saved>) {
  const { kind, rename = asItIs } = options;
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const seesCosts = can(SEE_COSTS);
  const record = useStepUpMutation((values: StockValues, headers) => {
    const field = stockField(values, seesCosts);
    return withRenamedFields(options.send(values, headers), (name) => field(rename(name)));
  }, options.refresh);
  const { form, formError, submitWith, unsaved } = useApiForm<StockValues>({
    schema: createStockSchema(kind),
    defaultValues: options.start,
    apiFields: STOCK_API_NAMES,
  });
  const save = submitWith(async (values) => {
    const saved = await record.mutateAsync(values);
    toast(t(options.done));
    options.onSaved(saved);
  }, isStepUpCancelled);
  return {
    form,
    seesCosts,
    screen: {
      title: t(options.title),
      allowed: can(options.permission),
      onSave: () => void save(),
      saveLabel: t(options.saveLabel),
      saving: record.isPending,
      unsaved,
      formError,
    },
  };
}
