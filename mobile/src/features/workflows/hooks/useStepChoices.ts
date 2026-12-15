import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import type { SelectOption } from '@/components';
import { useLocalizedName } from '@/localization';

import type { StepRead } from '../api/workflowsApi';
import { type Place, stagesOf } from '../utils/stages';
import { useApprovalCatalogQuery } from './useWorkflowQueries';

const RESOLVERS = [
  'direct_manager',
  'manager_level',
  'department_head',
  'role_in_scope',
  'specific_user',
] as const;
const isBuiltIn = (code: string) => (RESOLVERS as readonly string[]).includes(code);

/** What a step's form offers: where it may stand among the others, the ways to find who
 * decides it, and the organization's roles. */
export function useStepChoices(others: readonly StepRead[]) {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { data: catalog } = useApprovalCatalogQuery(true);
  return useMemo(() => {
    const stages = stagesOf(others).map((stage) =>
      stage.map((step) => name(step.name_en, step.name_ar)).join(t('app.listSeparator')),
    );
    const places: SelectOption<Place>[] = [
      { value: 'after:0', label: t('workflows.places.first') },
      ...stages.flatMap((steps, index): SelectOption<Place>[] => [
        { value: `with:${index + 1}`, label: t('workflows.places.with', { steps }) },
        { value: `after:${index + 1}`, label: t('workflows.places.after', { steps }) },
      ]),
    ];
    const found = new Set(catalog?.resolvers.map((resolver) => resolver.code));
    // A module's own way to find an approver shows its code, if it needs no settings.
    const added = (catalog?.resolvers ?? []).filter(
      ({ code, config_schema }) => !isBuiltIn(code) && !config_schema.required,
    );
    return {
      places,
      resolvers: [
        ...RESOLVERS.filter((code) => found.has(code)).map((code) => ({
          value: code as string,
          label: t(`workflows.resolvers.${code}`),
        })),
        ...added.map(({ code }) => ({ value: code, label: code })),
      ],
      roles: (catalog?.roles ?? []).map((role) => ({
        value: role.code,
        label: name(role.name_en, role.name_ar),
      })),
    };
  }, [others, catalog, name, t]);
}

export type StepChoices = ReturnType<typeof useStepChoices>;
