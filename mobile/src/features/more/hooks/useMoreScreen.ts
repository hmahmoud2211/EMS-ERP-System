import { useTranslation } from 'react-i18next';
import { Alert } from 'react-native';

import { useSessionSummary } from '@/hooks/useSessionSummary';
import { signOut } from '@/providers/session';

/** More before profile, preferences, and Administration (P1-23, P1-24): the account and sign-out. */
export function useMoreScreen() {
  const { t } = useTranslation();
  const summary = useSessionSummary();
  const confirmSignOut = () => {
    Alert.alert(t('more.signOut.title'), t('more.signOut.message'), [
      { text: t('actions.cancel'), style: 'cancel' },
      { text: t('actions.signOut'), style: 'destructive', onPress: () => void signOut() },
    ]);
  };
  return { summary, confirmSignOut };
}
