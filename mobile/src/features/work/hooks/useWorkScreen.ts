import { router } from 'expo-router';
import { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ModuleCardProps } from '@/components';
import type { NavigationCategory } from '@/config/modules';
import { useAccessibleModules } from '@/permissions';
import { matchesTerm } from '@/utils/matchesTerm';

import { CATEGORY_TONES } from '../constants/categoryTones';

export interface ModuleGroup {
  category: NavigationCategory;
  /** Translated. */
  title: string;
  modules: (ModuleCardProps & { id: string })[];
}

// With fewer, they are all in view.
const SEARCH_FROM = 6;

/**
 * Modules (MODULE_REGISTRY §3, D-116): every module the user can open, those they work in first,
 * then their workspace, then administration, grouped by category; and a search among them.
 */
export function useWorkScreen() {
  const { t } = useTranslation();
  const work = useAccessibleModules('work');
  const workspace = useAccessibleModules('more');
  const administration = useAccessibleModules('admin');
  const [search, setSearch] = useState('');
  const entries = useMemo(
    () => [...work, ...workspace, ...administration],
    [work, workspace, administration],
  );
  const groups = useMemo(() => {
    // Each placement is sorted by category already, so the groups come out in order.
    const byCategory = new Map<NavigationCategory, ModuleGroup>();
    for (const { id, category, titleKey, aboutKey, icon, route } of entries) {
      const card = { id, title: t(titleKey), about: t(aboutKey), icon };
      if (!matchesTerm(search, [card.title, card.about])) continue;
      const title = t(`nav.categories.${category}`);
      const group = byCategory.get(category) ?? { category, title, modules: [] };
      const open = () => router.push(route);
      group.modules.push({ ...card, tone: CATEGORY_TONES[category], onPress: open });
      byCategory.set(category, group);
    }
    return [...byCategory.values()];
  }, [entries, search, t]);
  return {
    groups,
    search,
    setSearch,
    searchable: entries.length >= SEARCH_FROM,
    clear: () => setSearch(''),
  };
}
