import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { AppIconName, HubSection } from '@/components';
import type { AppRoute } from '@/config/routes';
import type { TranslationKey } from '@/localization';
import { usePermissions } from '@/permissions';

export interface HubLink {
  key: string;
  title: TranslationKey;
  route: AppRoute;
  icon: AppIconName;
  /** Any one of these opens the section. */
  permissions: readonly string[];
}

/** A hub's sections the user may open, and whether there is any (Rule §16: the API checks). */
export function useHubSections(links: readonly HubLink[]): {
  allowed: boolean;
  sections: HubSection[];
} {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const sections = links
    .filter((link) => link.permissions.some(can))
    .map((link) => ({
      key: link.key,
      title: t(link.title),
      icon: link.icon,
      onPress: () => router.push(link.route),
    }));
  return { allowed: sections.length > 0, sections };
}
