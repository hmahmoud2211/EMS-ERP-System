import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionBar,
  ActionList,
  AppButton,
  AppCard,
  DetailRow,
  EmptyState,
  LifecycleBadge,
  QueryState,
  ScreenContainer,
} from '@/components';

import { SectionFields } from '../components/SectionFields';
import { useFormVersionScreen } from '../hooks/useFormVersionScreen';

/** One version of a form: its sections and their fields, in the order they are filled in. */
export function FormVersionScreen() {
  const { t } = useTranslation();
  const { title, allowed, query, version, addSection, actions } = useFormVersionScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!version) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  const footer = addSection && (
    <ActionBar>
      <AppButton label={t('formBuilder.newSection')} icon="plus" onPress={addSection} />
    </ActionBar>
  );
  return (
    <ScreenContainer scroll title={title} footer={footer}>
      <AppCard>
        <DetailRow label={t('formBuilder.one')} value={version.form} />
        <DetailRow label={t('records.fields.status')}>
          <LifecycleBadge status={version.status} />
        </DetailRow>
      </AppCard>
      {version.sections.length === 0 && (
        <EmptyState title={t('formBuilder.noFields')} icon="form-select" />
      )}
      {version.sections.map(({ key, ...section }) => (
        <SectionFields key={key} {...section} />
      ))}
      <ActionList title={t('actions.title')} items={actions} />
    </ScreenContainer>
  );
}
