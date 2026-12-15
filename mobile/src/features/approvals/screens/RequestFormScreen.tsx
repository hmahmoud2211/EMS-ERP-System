import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, QueryState, ScreenContainer, StateMessage } from '@/components';

import { RequestForm } from '../components/RequestForm';
import { useRequestFormScreen } from '../hooks/useRequestFormScreen';

/** A new request from its type's form, or a draft or returned one to change (D-090). */
export function RequestFormScreen() {
  const { t } = useTranslation();
  const screen = useRequestFormScreen();
  if (!screen.allowed) return <AccessDeniedScreen title={screen.title} />;
  if (screen.draft && screen.editable) {
    return <RequestForm title={screen.title} intro={screen.intro} draft={screen.draft} />;
  }
  return (
    <ScreenContainer title={screen.title}>
      {screen.query.data ? (
        <StateMessage
          icon="alert-circle-outline"
          title={t(screen.editable ? 'approvals.formUnknown' : 'approvals.notEditable')}
        />
      ) : (
        <QueryState query={screen.query} />
      )}
    </ScreenContainer>
  );
}
