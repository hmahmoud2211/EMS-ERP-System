import { useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';

import { usePermissions } from '@/permissions';

import { type FormSectionData, formVersionsApi } from '../api/formsApi';
import { formVersionKeys, useFormVersionQuery } from './useFormQueries';

type Params = Record<'formId' | 'versionId' | 'fieldKey' | 'sectionKey' | 'section', string>;

/** The draft that a field or a section of it is edited in, from the route. The API takes all of
 * a form's sections each time, so a change sends the others back as they are. */
export function useFormDraft() {
  const { can } = usePermissions();
  const params = useLocalSearchParams<Params>();
  const { versionId = '' } = params;
  const allowed = can('approvals.forms.manage');
  const query = useFormVersionQuery(versionId, allowed);
  return {
    params,
    allowed,
    query,
    sections: useMemo(() => query.data?.sections ?? [], [query.data]),
    replace: (sections: FormSectionData[]) => formVersionsApi.replaceSections(versionId, sections),
    refresh: [formVersionKeys.all],
  };
}
