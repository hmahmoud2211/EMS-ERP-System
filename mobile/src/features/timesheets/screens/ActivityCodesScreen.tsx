import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useActivityCodesScreen } from '../hooks/useActivityCodesScreen';

/** The activities that the organization's employees spend their time on. */
export function ActivityCodesScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useActivityCodesScreen();
  return (
    <ListScreen
      {...list}
      title={t('timesheets.activities.title')}
      searchLabel={t('timesheets.activities.search')}
      keyExtractor={(activity) => activity.id}
      renderItem={(activity) => <RecordRow {...row(activity)} />}
      empty={{
        title: t('timesheets.activities.empty'),
        message: t('timesheets.activities.emptyMessage'),
        icon: 'shape-outline',
      }}
      twoLine
    />
  );
}
