import { useTranslation } from 'react-i18next';

import { BentoCell, BentoGrid, LoadingState, NoticeCard, ScreenContainer } from '@/components';
import { RecentActivity } from '@/features/notifications';
import { QuickActionsRow } from '@/features/quick-actions';

import { HomeHeader } from '../components/HomeHeader';
import { OverviewCard } from '../components/OverviewCard';
import { useHomeScreen } from '../hooks/useHomeScreen';

export function HomeScreen() {
  const { t } = useTranslation();
  const home = useHomeScreen();
  if (!home) return <LoadingState />;
  return (
    <ScreenContainer
      scroll
      inTabs
      onRefresh={home.refresh}
      header={<HomeHeader greeting={home.greeting} name={home.name} />}
    >
      {home.mfaRequired && (
        <NoticeCard
          tone="warning"
          title={t('security.mfa.requiredTitle')}
          message={t('home.notices.mfaEnrollment')}
          action={{ label: t('home.notices.mfaAction'), onPress: home.setUpMfa }}
        />
      )}
      <OverviewCard attends={home.attends} />
      <QuickActionsRow />
      <BentoGrid>
        {home.widgets.map(({ id, wide, Component }) => (
          <BentoCell key={id} wide={wide}>
            <Component />
          </BentoCell>
        ))}
      </BentoGrid>
      {home.notifies && <RecentActivity />}
    </ScreenContainer>
  );
}
