import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppCard,
  AppText,
  DetailRow,
  LifecycleBadge,
  QueryState,
  ScreenContainer,
} from '@/components';

import { useReservationScreen } from '../hooks/useReservationScreen';

/** One reservation: what is kept and for what, with issuing and releasing it. */
export function ReservationScreen() {
  const { t } = useTranslation();
  const { allowed, query, reservation, actions } = useReservationScreen();
  const title = t('inventory.reservations.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!reservation) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <AppCard>
        <AppText variant="title" accessibilityRole="header">
          {reservation.product}
        </AppText>
        <LifecycleBadge status={reservation.status} />
        {reservation.note && <AppText>{reservation.note}</AppText>}
        {reservation.rows.map(
          ([key, value]) =>
            value && (
              <DetailRow
                key={key}
                label={t(`inventory.reservations.fields.${key}`)}
                value={value}
              />
            ),
        )}
      </AppCard>
      <ActionList title={t('actions.title')} items={actions} />
    </ScreenContainer>
  );
}
