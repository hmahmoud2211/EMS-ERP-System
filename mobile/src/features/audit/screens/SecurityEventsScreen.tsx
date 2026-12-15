import { useTranslation } from 'react-i18next';

import { ListItem, ListScreen } from '@/components';

import { SeverityBadge } from '../components/SeverityBadge';
import { useSecurityEventsScreen } from '../hooks/useSecurityEventsScreen';

/** Security alerts, each with its severity, newest first. */
export function SecurityEventsScreen() {
  const { t } = useTranslation();
  const screen = useSecurityEventsScreen();
  return (
    <ListScreen
      title={t('audit.security.title')}
      allowed={screen.allowed}
      query={screen.query}
      keyExtractor={(event) => event.id}
      renderItem={(event) => {
        const row = screen.row(event);
        return (
          <ListItem
            title={row.title}
            subtitle={row.subtitle}
            trailing={<SeverityBadge severity={row.severity} />}
            accessibilityLabel={row.label}
          />
        );
      }}
      empty={{ title: t('audit.security.empty'), icon: 'shield-check-outline' }}
      twoLine
    />
  );
}
