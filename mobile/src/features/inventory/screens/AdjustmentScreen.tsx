import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  ListGroup,
  ListItem,
  NoticeCard,
  QueryState,
  ReasonSheet,
  ScreenContainer,
} from '@/components';

import { AdjustmentCard } from '../components/AdjustmentCard';
import { KIND_ICONS } from '../constants/products';
import { useAdjustmentScreen } from '../hooks/useAdjustmentScreen';

/** An adjustment, for whoever decides on it and for whoever asked. */
export function AdjustmentScreen() {
  const { t } = useTranslation();
  const { allowed, query, adjustment, links, actions, line } = useAdjustmentScreen();
  const title = adjustment?.number ?? t('inventory.adjustments.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!adjustment) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <AdjustmentCard adjustment={adjustment} />
      {actions.waits && (
        <NoticeCard
          title={t('inventory.adjustments.waitsTitle')}
          message={t('inventory.adjustments.waitsMessage')}
        />
      )}
      <ListGroup title={t('inventory.lines.title')}>
        {adjustment.lines.map((each) => (
          <ListItem key={each.id} {...line(each)} icon={KIND_ICONS[each.product.kind]} />
        ))}
      </ListGroup>
      <ActionList title={t('actions.title')} items={[...actions.items, ...links]} />
      <ReasonSheet {...actions.reject} />
    </ScreenContainer>
  );
}
