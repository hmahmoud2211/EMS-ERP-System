import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, AppText, EmptyState, QueryState, ScreenContainer } from '@/components';

import { FormPreview } from '../components/FormPreview';
import { useFormPreviewScreen } from '../hooks/useFormPreviewScreen';

/** A version of a form, to try before it is published. */
export function FormPreviewScreen() {
  const { t } = useTranslation();
  const { allowed, query, definition } = useFormPreviewScreen();
  const title = t('formBuilder.preview');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!query.data) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <AppText tone="secondary">{t('formBuilder.previewIntro')}</AppText>
      {definition ? (
        <FormPreview definition={definition} />
      ) : (
        <EmptyState title={t('formBuilder.noFields')} icon="form-select" />
      )}
    </ScreenContainer>
  );
}
