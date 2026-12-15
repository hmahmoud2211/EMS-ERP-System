import { useTranslation } from 'react-i18next';

import { StatusBadge } from '@/components';

import { USER_STATE_TONES, type UserState } from '../utils/userState';

export function UserStateBadge({ state }: { state: UserState }) {
  const { t } = useTranslation();
  return <StatusBadge label={t(`users.status.${state}`)} tone={USER_STATE_TONES[state]} />;
}
