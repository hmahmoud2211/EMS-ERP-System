import { useTranslation } from 'react-i18next';
import { Linking } from 'react-native';

import { useToast } from '@/components/AppToast';
import type { AppIconName } from '@/constants/icons';

export interface Reachable {
  mobile?: string | null;
  phone?: string | null;
  email?: string | null;
  website?: string | null;
}

export interface ReachItem {
  key: string;
  /** Translated: "Call the mobile". */
  label: string;
  /** The number or address itself. */
  value: string;
  icon: AppIconName;
  open: () => void;
}

const dialled = (number: string) => `tel:${number.replace(/[^+\d]/g, '')}`;
const address = (site: string) => (/^https?:\/\//.test(site) ? site : `https://${site}`);

/** The ways to reach somebody, each opening the device's own app for it. */
export function useReach(who: Reachable | null | undefined): ReachItem[] {
  const { t } = useTranslation();
  const toast = useToast();
  const open = (url: string) => () => {
    Linking.openURL(url).catch(() => toast(t('reach.failed')));
  };
  const item = (
    key: keyof Reachable,
    icon: AppIconName,
    link: (value: string) => string,
  ): ReachItem[] => {
    const value = who?.[key];
    return value ? [{ key, label: t(`reach.${key}`), value, icon, open: open(link(value)) }] : [];
  };
  return [
    ...item('mobile', 'cellphone', dialled),
    ...item('phone', 'phone-outline', dialled),
    ...item('email', 'email-outline', (email) => `mailto:${email}`),
    ...item('website', 'earth', address),
  ];
}
