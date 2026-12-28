import { router, useLocalSearchParams } from 'expo-router';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useActiveContractSource, useContractName } from '@/features/contracts';
import { useCustomerSource } from '@/features/crm';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';
import { usePermissions } from '@/permissions';

import { type ProjectCreate, type ProjectRead, projectsApi } from '../api/projectsApi';
import { createStartSchema, type StartValues } from '../schemas/projectSchemas';
import { emptyStart, toStartBody } from '../utils/projectValues';
import { useProjectChoices } from './useProjectChoices';
import { AFTER_PROJECT_CHANGE, CREATE, projects, UPDATE } from './useProjectQueries';

const FIELDS = Object.keys(emptyStart(null, false)).filter(
  (name) => name !== 'source',
) as (keyof StartValues)[];

/**
 * A new project (D-135, D-138): from a contract that is signed and running, once, or without one,
 * such as internal work. A contract's page names it in the route (`contractId`); one that already
 * has a project says so.
 */
export function useProjectStartScreen() {
  const { t } = useTranslation();
  const { can, moduleOn } = usePermissions();
  const { contractId = null } = useLocalSearchParams<{ contractId?: string }>();
  // Whoever sees no contracts picks none: the API would not take one.
  const contracts = moduleOn('contracts') && can('contracts.view');
  const customers = moduleOn('crm') && can('crm.view');
  const { form, screen } = useRecordForm({
    param: 'projectId',
    permissions: { create: CREATE, update: UPDATE },
    useRecord: projects.useOne,
    send: {
      create: (body: ProjectCreate, headers?: ActionHeaders) => projectsApi.create(body, headers),
      update: () => Promise.reject(new Error('A project is changed in its own form.')),
    },
    refresh: AFTER_PROJECT_CHANGE,
    schema: createStartSchema,
    empty: emptyStart(contractId, contracts),
    toValues: () => {
      throw new Error('A project is changed in its own form.');
    },
    toBody: toStartBody,
    apiFields: FIELDS,
    titles: {
      create: 'projects.new',
      update: 'projects.edit',
      created: 'projects.done.created',
      saved: 'records.done.saved',
    },
    onSaved: (project: ProjectRead) =>
      router.replace({ pathname: ROUTES.project, params: { projectId: project.id } }),
  });
  const { control } = form;
  const [source, chosen] = useWatch({ control, name: ['source', 'contract_id'] });
  const fromContract = source === 'contract';
  const started = projects.useAll(fromContract && chosen !== null, { contract_id: chosen ?? '' })
    .data?.[0];
  const activeContracts = useActiveContractSource();
  const contractLabel = useContractName(contracts ? contractId : null);
  const customerSource = useCustomerSource();
  const running = fromContract ? started : undefined;
  return {
    // One already started is opened, not started again.
    screen: { ...screen, readOnly: running !== undefined },
    control,
    fromContract,
    sources: contracts
      ? [
          { value: 'contract', label: t('projects.start.contract') },
          { value: 'none', label: t('projects.start.none') },
        ]
      : null,
    contract: { source: activeContracts, valueLabel: contractLabel },
    customers: customers ? customerSource : null,
    choices: useProjectChoices(CREATE),
    started: running
      ? {
          number: running.number,
          onOpen: () =>
            router.replace({ pathname: ROUTES.project, params: { projectId: running.id } }),
        }
      : null,
  };
}
