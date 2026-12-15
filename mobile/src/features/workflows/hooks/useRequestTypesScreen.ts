import { ROUTES } from '@/config/routes';
import { useRecordKindTitle } from '@/hooks/useRecordKindTitle';
import { useRecordList } from '@/hooks/useRecordList';
import { joinDetails, useLocalizedName } from '@/localization';

import type { RequestTypeRead } from '../api/workflowsApi';
import { requestTypes } from './useWorkflowQueries';

const MANAGE = 'approvals.request_types.manage';

/** What people may ask for, each with its form and its workflow. */
export function useRequestTypesScreen() {
  const name = useLocalizedName();
  const kind = useRecordKindTitle();
  return useRecordList<RequestTypeRead>({
    view: 'approvals.workflows.view',
    useList: requestTypes.useList,
    describe: (item) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: joinDetails([item.code, kind(item.entity_type)]),
      inactive: !item.active,
    }),
    open: { permission: MANAGE, route: ROUTES.requestType, param: 'requestTypeId' },
    create: {
      permission: MANAGE,
      route: ROUTES.newRequestType,
      label: 'workflows.requestTypes.new',
    },
  });
}
