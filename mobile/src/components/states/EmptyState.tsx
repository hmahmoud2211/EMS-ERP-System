import { useTranslation } from 'react-i18next';

import type { AppIconName } from '../AppIcon';
import { StateMessage } from './StateMessage';

export interface EmptyStateProps {
  /** `empty`: nothing yet. `noResults`: nothing matches the search or filters. */
  variant?: 'empty' | 'noResults';
  /** Translated; defaults to the variant's own text. */
  title?: string;
  message?: string;
  icon?: AppIconName;
  /** One permission-aware action, such as "Add user" or "Clear filters". */
  action?: { label: string; onPress: () => void };
}

/** No data (DESIGN_SYSTEM §9). Access denied and offline have their own states. */
export function EmptyState({ variant = 'empty', title, message, icon, action }: EmptyStateProps) {
  const { t } = useTranslation();
  const noResults = variant === 'noResults';
  return (
    <StateMessage
      icon={icon ?? (noResults ? 'magnify' : 'inbox-outline')}
      title={title ?? t(noResults ? 'states.noResultsTitle' : 'states.emptyTitle')}
      message={message ?? (noResults ? t('states.noResultsMessage') : undefined)}
      action={action}
    />
  );
}
