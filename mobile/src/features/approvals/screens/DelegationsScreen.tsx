import { useTranslation } from 'react-i18next';

import { AppText, ListScreen } from '@/components';

import { DelegationRow } from '../components/DelegationRow';
import { useDelegationsScreen } from '../hooks/useDelegationsScreen';

/** Who decides the user's approvals while they are away, and whose they decide. */
export function DelegationsScreen() {
  const { t } = useTranslation();
  const screen = useDelegationsScreen();
  return (
    <ListScreen
      title={t('approvals.delegations.title')}
      allowed={screen.allowed}
      query={screen.query}
      header={<AppText tone="secondary">{t('approvals.delegations.intro')}</AppText>}
      keyExtractor={(delegation) => delegation.id}
      renderItem={(delegation) => (
        <DelegationRow delegation={delegation} end={screen.endOf(delegation)} />
      )}
      empty={{ title: t('approvals.delegations.empty'), icon: 'account-switch-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
