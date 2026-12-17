import { useTranslation } from 'react-i18next';

import { ListItem, ListScreen, SectionHeader } from '@/components';

import { FiguresCard } from '../components/FiguresCard';
import { useBalanceScreen } from '../hooks/useBalanceScreen';
import { useBalanceText } from '../hooks/useBalanceText';

/** What a balance is made of: its figures, and every entry of its ledger. */
export function BalanceScreen() {
  const { t } = useTranslation();
  const text = useBalanceText();
  const { allowed, title, employee, account, balance, query, row } = useBalanceScreen();
  return (
    <ListScreen
      title={title}
      allowed={allowed}
      query={query}
      header={
        <>
          {employee && <SectionHeader title={employee} />}
          {account && balance && <FiguresCard balance={balance} year={text.year(account)} />}
          <SectionHeader title={t('leave.ledger.title')} />
        </>
      }
      keyExtractor={(entry) => entry.id}
      renderItem={(entry) => <ListItem {...row(entry)} />}
      empty={{ title: t('leave.ledger.empty'), icon: 'history' }}
      twoLine
    />
  );
}
