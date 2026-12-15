import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useFormsScreen } from '../hooks/useFormsScreen';

/** The organization's request forms (D-090). */
export function FormsScreen() {
  const { t } = useTranslation();
  const screen = useFormsScreen();
  return (
    <ListScreen
      title={t('formBuilder.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('formBuilder.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...screen.row(item)} />}
      empty={{ title: t('formBuilder.empty'), icon: 'form-select' }}
      create={screen.create}
      twoLine
    />
  );
}
