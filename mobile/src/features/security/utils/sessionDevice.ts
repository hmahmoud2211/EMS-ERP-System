import type { TFunction } from 'i18next';

import type { AppIconName } from '@/components';

import type { SessionRead } from '../api/securityApi';

/** How a session's device is named: the name it sent, else its platform. */
export function sessionDeviceName(session: SessionRead, t: TFunction): string {
  if (session.device_name) return session.device_name;
  if (session.platform) return t(`security.sessions.platforms.${session.platform}`);
  return t('security.sessions.unknownDevice');
}

export function sessionIcon(session: SessionRead): AppIconName {
  return session.platform ? 'cellphone' : 'monitor';
}
