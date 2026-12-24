import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  AppCard,
  DetailRow,
  ListGroup,
  ListItem,
  LtrText,
  QueryState,
  RelatedGroup,
  ScreenContainer,
} from '@/components';

import { SerialStatusBadge } from '../components/SerialStatusBadge';
import { TraceStep } from '../components/TraceStep';
import { useSerialScreen } from '../hooks/useSerialScreen';

/** The trace of a serial number: where the item is, and how it came there. */
export function SerialScreen() {
  const { t } = useTranslation();
  const { allowed, query, serial, trace } = useSerialScreen();
  const title = t('inventory.serials.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!serial) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <AppCard>
        <LtrText variant="title" accessibilityRole="header">
          {serial.number}
        </LtrText>
        <SerialStatusBadge status={serial.status} />
        <DetailRow label={t('inventory.serials.place')} value={serial.place} />
      </AppCard>
      <ListGroup>
        <ListItem
          title={serial.product}
          icon="package-variant-closed"
          onPress={serial.openProduct}
        />
      </ListGroup>
      <RelatedGroup
        title={t('inventory.serials.trace')}
        query={trace.query}
        empty={t('inventory.moves.empty')}
        renderItem={(move, last) => <TraceStep step={trace.step(move)} last={last} />}
        timeline
      />
    </ScreenContainer>
  );
}
