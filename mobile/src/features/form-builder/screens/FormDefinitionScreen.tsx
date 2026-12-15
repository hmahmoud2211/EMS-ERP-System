import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppCard,
  DetailRow,
  QueryState,
  RecordStatusRow,
  ScreenContainer,
  VersionList,
} from '@/components';

import { useFormDefinitionScreen } from '../hooks/useFormDefinitionScreen';

/** One request form, with its versions: new requests are filled in with the published one. */
export function FormDefinitionScreen() {
  const { t } = useTranslation();
  const { title, allowed, query, form, versions, actions } = useFormDefinitionScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!form) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <AppCard>
        <DetailRow label={t('records.fields.code')} value={form.code} ltr />
        <RecordStatusRow inactive={form.inactive} />
      </AppCard>
      <VersionList versions={versions} />
      <ActionList title={t('actions.title')} items={actions} />
    </ScreenContainer>
  );
}
