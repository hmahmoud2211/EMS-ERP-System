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
  /** What the route names, such as which of several lists it shows. */
  params?: Record<string, string>;
  icon: AppIconName;
  /** Any one of these opens the section. */
  permissions: readonly string[];
  /** The heading it stands under, shared with the links beside it; none for a short hub. */
  group?: TranslationKey;
  /** The module it belongs to, if it shows only while the organization uses that one. */
  module?: string;
}

/** A hub's sections the user may open, and whether there is any (Rule §16: the API checks). */
export function useHubSections(links: readonly HubLink[]): {
  allowed: boolean;
  sections: HubSection[];
} {
  const { t } = useTranslation();
  const { can, moduleOn } = usePermissions();
  const sections = links
    .filter((link) => (!link.module || moduleOn(link.module)) && link.permissions.some(can))
    .map((link) => ({
      key: link.key,
      group: link.group && t(link.group),
      title: t(link.title),
      icon: link.icon,
      onPress: () => router.push({ pathname: link.route, params: link.params }),
    }));
  return { allowed: sections.length > 0, sections };
}
