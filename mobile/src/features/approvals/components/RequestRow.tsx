import { useTranslation } from 'react-i18next';

import { LifecycleBadge, ListItem } from '@/components';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';

import type { RequestListItem } from '../api/approvalsApi';

export interface RequestRowProps {
  request: RequestListItem;
  onPress: () => void;
}

/** One of the user's own requests: what it is, its number, its amount, and where it stands. */
export function RequestRow({ request, onPress }: RequestRowProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const status = useLifecycleLabel();
  const title = name(request.request_type.name_en, request.request_type.name_ar);
  const details = [
    request.number,
    request.amount && format.money(request.amount.amount, request.amount.currency),
    format.date(request.submitted_at ?? request.created_at),
  ].filter(Boolean);
  return (
    <ListItem
      title={title}
      subtitle={joinDetails(details)}
      trailing={<LifecycleBadge status={request.status} />}
      accessibilityLabel={[title, ...details, status(request.status)].join(t('app.listSeparator'))}
      onPress={onPress}
    />
  );
}
