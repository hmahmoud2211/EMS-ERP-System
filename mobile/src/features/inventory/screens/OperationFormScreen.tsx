import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, QueryState, ScreenContainer } from '@/components';

import { OperationForm } from '../components/OperationForm';
import { useNewOperation } from '../hooks/useOperationFormScreen';

/** A new receipt, issue, or transfer: the route says which, and what an issue was reserved as. */
export function OperationFormScreen() {
  const { t } = useTranslation();
  const { kind, title, allowed, reservation, waiting } = useNewOperation();
  if (!allowed) return <AccessDeniedScreen title={t(title)} />;
  if (waiting) {
    return (
      <ScreenContainer title={t(title)}>
        <QueryState query={waiting} />
      </ScreenContainer>
    );
  }
  return <OperationForm kind={kind} reservation={reservation} />;
}
