import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  ListGroup,
  ListItem,
  QueryState,
  ScreenContainer,
} from '@/components';

import { OperationCard } from '../components/OperationCard';
import { KIND_ICONS } from '../constants/products';
import { useOperationScreen } from '../hooks/useOperationScreen';

/** An operation: what it moved, and what may follow it, such as a return. */
export function OperationScreen() {
  const { t } = useTranslation();
  const { allowed, query, operation, when, actions, move } = useOperationScreen();
  const title = operation?.number ?? t('inventory.operations.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!operation) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <OperationCard operation={operation} when={when} />
      <ListGroup title={t('inventory.lines.title')}>
        {operation.moves.map((each) => {
          const { open, ...row } = move(each);
          return (
            <ListItem key={each.id} {...row} icon={KIND_ICONS[each.product.kind]} onPress={open} />
          );
        })}
      </ListGroup>
      <ActionList title={t('actions.title')} items={actions} />
    </ScreenContainer>
  );
}
