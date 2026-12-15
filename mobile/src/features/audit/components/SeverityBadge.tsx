import { useTranslation } from 'react-i18next';

import { StatusBadge, type StatusBadgeProps } from '@/components';

import type { SecurityEventRead } from '../api/auditApi';

type Severity = SecurityEventRead['severity'];

const TONES: Record<Severity, NonNullable<StatusBadgeProps['tone']>> = {
  info: 'info',
  warning: 'warning',
  high: 'danger',
  critical: 'danger',
};

export interface SeverityBadgeProps {
  severity: Severity;
}

/** A security event's severity, as a label and a tone: never colour alone. */
export function SeverityBadge({ severity }: SeverityBadgeProps) {
  const { t } = useTranslation();
  return <StatusBadge label={t(`audit.security.severity.${severity}`)} tone={TONES[severity]} />;
}
