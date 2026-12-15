import { useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import {
  type DynamicFormDefinition,
  type DynamicFormValues,
  parseFormDefinition,
} from '@/components';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import type { RequestRead } from '../api/approvalsApi';
import { isEditable } from '../utils/approvalStatuses';
import { requests, useRequestTypeFormQuery } from './useApprovalQueries';

/** What the form starts from: a request type, or a draft or returned request being edited. */
export interface RequestDraft {
  requestTypeId: string;
  definition: DynamicFormDefinition;
  stored: DynamicFormValues['values'];
  saved: Pick<RequestRead, 'id' | 'version'> | null;
  names: RequestRead['names'];
  files: RequestRead['files'];
}

/** A new request of a type, under its form's published version; or one to change. */
export function useRequestFormScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const params = useLocalSearchParams<{ requestTypeId?: string; requestId?: string }>();
  const { requestTypeId = '', requestId = '' } = params;
  const allowed = can('approvals.requests.create');
  const editing = requestId !== '';
  const type = useRequestTypeFormQuery(requestTypeId, allowed && !editing);
  const request = requests.useOne(requestId, allowed && editing);
  const query = editing ? request : type;
  const draft = useMemo((): RequestDraft | null => {
    const form = editing ? request.data?.form : type.data;
    const definition = form ? parseFormDefinition(form) : null;
    if (definition === null) return null;
    return {
      requestTypeId: request.data?.request_type.id ?? requestTypeId,
      definition,
      stored: request.data?.values ?? {},
      saved: request.data ? { id: request.data.id, version: request.data.version } : null,
      names: request.data?.names ?? {},
      files: request.data?.files ?? [],
    };
  }, [editing, request.data, type.data, requestTypeId]);
  const titled = request.data?.request_type ?? type.data;
  const described = type.data?.description_en || type.data?.description_ar;
  return {
    title: titled ? name(titled.name_en, titled.name_ar) : t('approvals.new'),
    intro: described ? name(type.data?.description_en, type.data?.description_ar) : null,
    allowed,
    query,
    draft,
    // A request can't be changed once it is in review, such as after another device submitted it.
    editable: !request.data || isEditable(request.data.status),
  };
}
