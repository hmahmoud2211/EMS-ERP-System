import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';
import { useLocalizedName } from '@/localization';

import type { JournalRead } from '../api/structuresApi';
import { journals } from './useFinanceQueries';

const MANAGE = 'finance.accounts.manage';

/** The journals, each with its own series of entry numbers. */
export function useJournalsScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  return useRecordList<JournalRead>({
    view: 'finance.view',
    useList: journals.useList,
    describe: (item) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: [
        item.code,
        t(`finance.journals.types.${item.journal_type}`),
        item.is_default && t('finance.journals.default'),
      ]
        .filter(Boolean)
        .join(' · '),
      inactive: item.status === 'inactive',
    }),
    open: { permission: MANAGE, route: ROUTES.journal, param: 'journalId' },
    create: { permission: MANAGE, route: ROUTES.newJournal, label: 'finance.journals.new' },
  });
}
