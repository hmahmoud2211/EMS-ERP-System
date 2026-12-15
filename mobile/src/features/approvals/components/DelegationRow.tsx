import { useTranslation } from 'react-i18next';

import { LifecycleBadge, ListItem } from '@/components';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';

import type { DelegationRead } from '../api/approvalsApi';
import { delegationStatus } from '../utils/delegationValues';

export interface DelegationRowProps {
  delegation: DelegationRead;
  /** Ends it, for whoever may. */
  end?: () => void;
}

/** Who decides for whom, when, and for which requests. */
export function DelegationRow({ delegation, end }: DelegationRowProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const label = useLifecycleLabel();
  const type = delegation.request_type;
  const title = t('approvals.delegations.row', {
    delegate: delegation.delegate?.display_name ?? '',
    delegator: delegation.delegator?.display_name ?? '',
  });
  const details = [
    t('values.range', {
      start: format.dateTime(delegation.starts_at),
      end: format.dateTime(delegation.ends_at),
    }),
    type && t('approvals.delegations.only', { type: name(type.name_en, type.name_ar) }),
  ].filter(Boolean);
  const status = delegationStatus(delegation, new Date());
  return (
    <ListItem
      title={title}
      subtitle={joinDetails(details)}
      trailing={<LifecycleBadge status={status} />}
      accessibilityLabel={[title, ...details, label(status)].join(t('app.listSeparator'))}
      accessibilityHint={end ? t('approvals.delegations.endHint') : undefined}
      onPress={end}
    />
  );
}
