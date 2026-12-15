import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useLanguage, useLocalizedName } from '@/localization';

import { type OrganizationRead, organizationsApi } from '../api/structureApi';
import {
  EDIT_ORGANIZATION_SCHEMA,
  MONTHS,
  NEW_ORGANIZATION_SCHEMA,
  type OrganizationValues,
} from '../schemas/organizationSchema';
import {
  EMPTY_ORGANIZATION,
  type OrganizationBody,
  toOrganizationBody,
  toOrganizationValues,
} from '../utils/organizationValues';
import { monthNames } from '../utils/monthNames';
import { organizations } from './useStructureQueries';
import { useOrganizationSource } from './useStructureSources';

function afterSave(organization: OrganizationRead, created: boolean) {
  const params = { organizationId: organization.id };
  if (created) router.replace({ pathname: ROUTES.organization, params });
  else if (router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.organization, params });
}

/** A new organization of the group (`organizations.create`), or one's details (`…update`). */
export function useOrganizationFormScreen() {
  const { t } = useTranslation();
  const language = useLanguage();
  const name = useLocalizedName();
  const parents = useOrganizationSource();
  const { organizationId } = useLocalSearchParams<{ organizationId?: string }>();
  const form = useRecordForm({
    param: 'organizationId',
    permissions: { create: 'organizations.create', update: 'organizations.update' },
    useRecord: organizations.useOne,
    send: {
      create: (body: OrganizationBody) =>
        organizationsApi.create({ ...body, base_currency_code: body.base_currency_code ?? '' }),
      update: organizationsApi.update,
    },
    refresh: [organizations.keys.all],
    schema: organizationId ? EDIT_ORGANIZATION_SCHEMA : NEW_ORGANIZATION_SCHEMA,
    empty: EMPTY_ORGANIZATION,
    toValues: toOrganizationValues,
    toBody: toOrganizationBody,
    apiFields: Object.keys(EMPTY_ORGANIZATION) as (keyof OrganizationValues)[],
    titles: {
      create: 'organizations.organizations.new',
      update: 'organizations.organizations.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const parent = form.record?.parent_organization;
  const months = useMemo(() => monthNames(language), [language]);
  return {
    ...form.screen,
    editing: form.editing,
    control: form.form.control,
    parents,
    parentLabel: parent ? name(parent.legal_name_en, parent.legal_name_ar) : null,
    months: MONTHS.map((value, index) => ({ value, label: months[index] ?? value })),
    languages: [
      { value: 'en' as const, label: t('language.names.en') },
      { value: 'ar' as const, label: t('language.names.ar') },
    ],
  };
}
