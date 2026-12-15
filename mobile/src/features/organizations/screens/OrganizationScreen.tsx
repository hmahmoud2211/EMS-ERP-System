import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppCard,
  DetailRow,
  QueryState,
  ScreenContainer,
  StatusBadge,
} from '@/components';

import { RecordStatusRow } from '../components/RecordStatusRow';
import { useOrganizationScreen } from '../hooks/useOrganizationScreen';

/** An organization: its names, registration, and settings, then what may be done to it. */
export function OrganizationScreen() {
  const { t } = useTranslation();
  const screen = useOrganizationScreen();
  const { organization: org } = screen;
  const title = org?.title ?? t('organizations.organizations.title');
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  if (!org) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={screen.query} />
      </ScreenContainer>
    );
  }
  const label = {
    names: t('organizations.organizations.names'),
    registration: t('organizations.organizations.registration'),
    settings: t('organizations.organizations.settings'),
  };
  return (
    <ScreenContainer scroll title={title}>
      {org.current && <StatusBadge label={t('organizations.organizations.current')} tone="info" />}
      <AppCard title={label.names}>
        <DetailRow label={t('organizations.fields.code')} value={org.code} ltr />
        <DetailRow
          label={t('organizations.organizations.legalNameEn')}
          value={org.legalNameEn}
          ltr
        />
        <DetailRow label={t('organizations.organizations.legalNameAr')} value={org.legalNameAr} />
        <DetailRow
          label={t('organizations.organizations.tradeNameEn')}
          value={org.tradeNameEn}
          ltr
        />
        <DetailRow label={t('organizations.organizations.tradeNameAr')} value={org.tradeNameAr} />
        <RecordStatusRow inactive={org.inactive} />
      </AppCard>
      <AppCard title={label.registration}>
        <DetailRow label={t('organizations.organizations.taxNo')} value={org.taxNo} ltr />
        <DetailRow
          label={t('organizations.organizations.commercialNo')}
          value={org.commercialNo}
          ltr
        />
      </AppCard>
      <AppCard title={label.settings}>
        <DetailRow label={t('organizations.organizations.country')} value={org.country} ltr />
        <DetailRow label={t('organizations.organizations.currency')} value={org.currency} ltr />
        <DetailRow label={t('organizations.organizations.timeZone')} value={org.timeZone} />
        <DetailRow label={t('organizations.organizations.language')} value={org.language} />
        <DetailRow label={t('organizations.organizations.fiscalStart')} value={org.fiscalStart} />
        <DetailRow label={t('organizations.organizations.parent')} value={org.parent} />
      </AppCard>
      <ActionList title={t('actions.title')} items={org.actions} />
    </ScreenContainer>
  );
}
