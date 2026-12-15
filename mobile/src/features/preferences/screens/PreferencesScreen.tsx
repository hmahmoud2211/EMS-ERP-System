import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem, ScreenContainer, SelectField } from '@/components';

import { usePreferencesScreen } from '../hooks/usePreferencesScreen';

export function PreferencesScreen() {
  const { t } = useTranslation();
  const preferences = usePreferencesScreen();
  return (
    <ScreenContainer scroll title={t('preferences.title')}>
      <ListGroup>
        <SelectField
          variant="row"
          icon="translate"
          label={t('preferences.language')}
          value={preferences.language}
          options={preferences.languages}
          onChange={preferences.changeLanguage}
          disabled={preferences.saving}
        />
        {preferences.showDigits && (
          <SelectField
            variant="row"
            icon="numeric"
            label={t('preferences.digits')}
            value={preferences.digits}
            options={preferences.digitStyles}
            onChange={preferences.changeDigits}
          />
        )}
        <SelectField
          variant="row"
          icon="theme-light-dark"
          label={t('preferences.theme')}
          value={preferences.theme}
          options={preferences.themes}
          onChange={preferences.changeTheme}
          disabled={preferences.saving}
        />
        <ListItem
          title={t('preferences.timeZone')}
          subtitle={preferences.timeZone}
          icon="earth"
          onPress={preferences.openTimeZone}
        />
      </ListGroup>
    </ScreenContainer>
  );
}
