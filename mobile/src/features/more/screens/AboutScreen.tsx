import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, ScreenContainer } from '@/components';

import { useAboutScreen } from '../hooks/useAboutScreen';

export function AboutScreen() {
  const { t } = useTranslation();
  const about = useAboutScreen();
  return (
    <ScreenContainer scroll title={t('about.title')}>
      {about.appName ? (
        <AppText variant="headline" accessibilityRole="header">
          {about.appName}
        </AppText>
      ) : null}
      <AppCard>
        <DetailRow label={t('about.version')} value={about.version} ltr />
        <DetailRow label={t('about.build')} value={about.build} />
        <DetailRow label={t('about.server')} value={about.server} ltr />
      </AppCard>
      <AppText tone="secondary">{t('about.support')}</AppText>
    </ScreenContainer>
  );
}
