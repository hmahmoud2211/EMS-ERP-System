import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { useStatusActions } from '@/hooks/useStatusActions';
import { isolateLtr, timeZoneLabel, useLanguage, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { organizationsApi } from '../api/structureApi';
import { monthNames } from '../utils/monthNames';
import { organizations } from './useStructureQueries';

/** One organization of the group: its registration and settings (`organizations.view`). */
export function useOrganizationScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const language = useLanguage();
  const { can } = usePermissions();
  const activeId = useBootstrapQuery().data?.active_organization_id;
  const { organizationId = '' } = useLocalSearchParams<{ organizationId: string }>();
  const allowed = can('organizations.view');
  const update = can('organizations.update');
  const query = organizations.useOne(organizationId, allowed);
  const organization = query.data;
  const months = useMemo(() => monthNames(language), [language]);
  const title = organization ? name(organization.legal_name_en, organization.legal_name_ar) : '';
  const status = useStatusActions({
    api: organizationsApi,
    refresh: organizations.keys.all,
    record: organization,
    name: title,
    allowed: update,
    deletable: false,
    onDeleted: () => undefined,
  });
  if (!organization) return { allowed, query, organization: null };
  const edit: ActionItem = {
    key: 'edit',
    label: t('actions.edit'),
    icon: 'pencil-outline',
    onPress: () => router.push({ pathname: ROUTES.editOrganization, params: { organizationId } }),
  };
  const parent = organization.parent_organization;
  return {
    allowed,
    query,
    organization: {
      title,
      current: organization.id === activeId,
      code: organization.code,
      legalNameEn: organization.legal_name_en,
      legalNameAr: organization.legal_name_ar,
      tradeNameEn: organization.trade_name_en,
      tradeNameAr: organization.trade_name_ar,
      taxNo: organization.tax_registration_no,
      commercialNo: organization.commercial_registration_no,
      country: organization.country_code,
      currency: organization.base_currency_code,
      timeZone: isolateLtr(timeZoneLabel(organization.timezone)),
      language: t(`language.names.${organization.default_locale}`),
      fiscalStart: months[organization.fiscal_year_start_month - 1] ?? null,
      parent: parent ? name(parent.legal_name_en, parent.legal_name_ar) : null,
      inactive: organization.status === 'inactive',
      actions: update ? [edit, ...status] : [],
    },
  };
}
