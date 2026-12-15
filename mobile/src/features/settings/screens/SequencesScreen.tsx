import { useTranslation } from 'react-i18next';

import { AppText, ListItem, ListScreen } from '@/components';

import { useSequencesScreen } from '../hooks/useSequencesScreen';

/** How the organization numbers its documents (D-088). */
export function SequencesScreen() {
  const { t } = useTranslation();
  const screen = useSequencesScreen();
  return (
    <ListScreen
      title={t('settings.sequences.title')}
      allowed={screen.allowed}
      query={screen.query}
      header={<AppText tone="secondary">{t('settings.sequences.intro')}</AppText>}
      keyExtractor={(sequence) => sequence.document_type}
      renderItem={(sequence) => <ListItem {...screen.row(sequence)} />}
      empty={{ title: t('settings.sequences.empty'), icon: 'numeric' }}
      twoLine
    />
  );
}
