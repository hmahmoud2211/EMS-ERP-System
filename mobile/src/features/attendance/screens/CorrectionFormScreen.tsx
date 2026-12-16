import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, EmptyState, QueryState, ScreenContainer } from '@/components';

import { CorrectionForm } from '../components/CorrectionForm';
import { useCorrectionFormScreen } from '../hooks/useCorrectionFormScreen';

/** What a day should have had: a correction to ask for or to change, or an entry by HR. */
export function CorrectionFormScreen() {
  const { t } = useTranslation();
  const { title, allowed, query, missing, form } = useCorrectionFormScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (form) return <CorrectionForm {...form} />;
  return (
    <ScreenContainer title={title}>
      {missing ? (
        <EmptyState title={t('attendance.days.notEmployed')} icon="calendar-remove-outline" />
      ) : (
        <QueryState query={query} />
      )}
    </ScreenContainer>
  );
}
