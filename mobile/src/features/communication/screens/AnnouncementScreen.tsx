import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppCard,
  AppText,
  FileRow,
  ListGroup,
  QueryState,
  ScreenContainer,
} from '@/components';

import { AnnouncementCard } from '../components/AnnouncementCard';
import { useAnnouncementScreen } from '../hooks/useAnnouncementScreen';

/** One announcement: what it says, its files, and for whoever writes it, what is left to do. */
export function AnnouncementScreen() {
  const { t } = useTranslation();
  const title = t('communication.one');
  const { allowed, query, item, texts, standing, actions } = useAnnouncementScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!item) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      {texts.map((text) => (
        <AppCard key={text.language}>
          <AppText variant="title" accessibilityRole="header">
            {text.title}
          </AppText>
          <AppText selectable>{text.body}</AppText>
        </AppCard>
      ))}
      {item.files.length > 0 && (
        <ListGroup title={t('communication.fields.files')}>
          {item.files.map((file) => (
            <FileRow key={file.id} file={file} />
          ))}
        </ListGroup>
      )}
      <AnnouncementCard item={item} standing={standing} />
      <ActionList title={t('actions.title')} items={actions} />
    </ScreenContainer>
  );
}
