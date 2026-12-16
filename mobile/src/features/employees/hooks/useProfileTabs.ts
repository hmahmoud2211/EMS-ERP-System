import { useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

/** The parts of an employee's page, as a link names them (`?tab=contracts`). */
export const PROFILE_TABS = ['record', 'contracts', 'personal', 'career'] as const;
export type ProfileTab = (typeof PROFILE_TABS)[number];

/**
 * The tabs of an employee's page, or of one's own: only those the reader may open. It starts on
 * the one the link names, or on the record.
 */
export function useProfileTabs(open: Record<ProfileTab, boolean>) {
  const { t } = useTranslation();
  const { tab: linked } = useLocalSearchParams<{ tab?: string }>();
  const [chosen, setChosen] = useState<ProfileTab | null>(null);
  const tabs = PROFILE_TABS.filter((tab) => open[tab]);
  return {
    tab: tabs.find((tab) => tab === (chosen ?? linked)) ?? 'record',
    tabs: tabs.map((value) => ({ value, label: t(`employees.tabs.${value}`) })),
    setTab: setChosen,
  };
}
