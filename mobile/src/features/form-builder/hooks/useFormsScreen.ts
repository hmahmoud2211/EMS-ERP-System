import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';
import { useLocalizedName } from '@/localization';

import type { FormRead } from '../api/formsApi';
import { forms } from './useFormQueries';

/** The forms that requests are filled in with. */
export function useFormsScreen() {
  const name = useLocalizedName();
  return useRecordList<FormRead>({
    view: 'approvals.workflows.view',
    useList: forms.useList,
    describe: (item) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: item.code,
      inactive: !item.active,
    }),
    open: { permission: 'approvals.workflows.view', route: ROUTES.form, param: 'formId' },
    create: {
      permission: 'approvals.forms.manage',
      route: ROUTES.newForm,
      label: 'formBuilder.new',
    },
  });
}
