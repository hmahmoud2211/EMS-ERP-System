import { useTranslation } from 'react-i18next';

import { ListItem } from '@/components';

import type { AssignmentScope } from '../api/accessApi';
import { useScopeName } from '../hooks/useScopeName';
import { joinDetails } from '@/localization';

export interface AssignmentRowProps {
  /** The role's name, in the interface language. */
  role: string;
  scopeType: AssignmentScope;
  scopeId: string | null;
  /** When it starts or ends, already formatted. */
  dates: string | null;
  /** Asks to remove the role; absent without `access.assignments.manage`. */
  onRemove?: () => void;
}

/** A role an account holds, and where it applies. */
export function AssignmentRow({ role, scopeType, scopeId, dates, onRemove }: AssignmentRowProps) {
  const { t } = useTranslation();
  const place = useScopeName(scopeType, scopeId);
  return (
    <ListItem
      title={role}
      subtitle={dates ? joinDetails([place, dates]) : place}
      icon="shield-key-outline"
      onPress={onRemove}
      accessibilityHint={onRemove && t('access.assignments.removeHint')}
    />
  );
}
