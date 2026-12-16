import { useTranslation } from 'react-i18next';

import { LifecycleBadge, StatusBadge } from '@/components';
import { useTimeZone } from '@/localization';
import { wallTimeOf } from '@/utils/zonedTime';

import type { CertificationRead, ContractRead } from '../api/profileApi';
import { certificateStatus, contractStatus } from '../utils/partStatus';

/** The calendar date where the user is. */
function useToday(): string {
  return wallTimeOf(new Date(), useTimeZone()).date;
}

/** Where a contract stands today: upcoming, running, ending soon, or ended. */
export function ContractStatusBadge({ contract }: { contract: ContractRead }) {
  const { t } = useTranslation();
  const status = contractStatus(contract, useToday());
  if (status !== 'ends_soon') return <LifecycleBadge status={status} />;
  return <StatusBadge label={t('employees.parts.endsSoon')} tone="warning" icon="clock-outline" />;
}

/** A certificate that ran out or soon will; nothing for one that is good for a while. */
export function CertificateStatusBadge({ certificate }: { certificate: CertificationRead }) {
  const { t } = useTranslation();
  const status = certificateStatus(certificate, useToday());
  if (status === null) return null;
  return status === 'expired' ? (
    <StatusBadge label={t('employees.parts.expired')} tone="danger" icon="alert-circle-outline" />
  ) : (
    <StatusBadge label={t('employees.parts.expiresSoon')} tone="warning" icon="clock-outline" />
  );
}
