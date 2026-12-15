import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { joinDetails, useLocalizedName } from '@/localization';

import type { ApprovalCatalog, StepRead } from '../api/workflowsApi';

/** Who decides a step, in words, such as "Finance manager · The requester's branch". */
export function useApproverText(catalog: ApprovalCatalog | undefined) {
  const { t } = useTranslation();
  const name = useLocalizedName();
  return useCallback(
    (step: Pick<StepRead, 'resolver_type' | 'resolver_config' | 'approver'>): string => {
      const { level, role: code, scope } = step.resolver_config;
      switch (step.resolver_type) {
        case 'direct_manager':
        case 'department_head':
          return t(`workflows.resolvers.${step.resolver_type}`);
        case 'manager_level':
          return t('workflows.managerAt', { level });
        case 'role_in_scope': {
          const role = catalog?.roles.find((each) => each.code === code);
          const place = scope === 'branch' || scope === 'department' ? scope : 'organization';
          return joinDetails([
            role ? name(role.name_en, role.name_ar) : String(code),
            t(`workflows.scopes.${place}`),
          ]);
        }
        case 'specific_user':
          return step.approver?.display_name ?? t('workflows.resolvers.specific_user');
        default:
          return step.resolver_type;
      }
    },
    [t, name, catalog],
  );
}
