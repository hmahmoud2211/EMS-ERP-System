import { useTranslation } from 'react-i18next';

import { AppText, FormScreen, FormSection, FormTextField, NoticeCard } from '@/components';

import { BrandPreview } from '../components/BrandPreview';
import { useBrandingScreen } from '../hooks/useBrandingScreen';

/** The organization's colours in the app, with a preview in both appearances. */
export function BrandingScreen() {
  const { t } = useTranslation();
  const { control, editable, draft, unreadable, screen } = useBrandingScreen();
  const field = (name: 'primary_color' | 'secondary_color', color: 'primary' | 'secondary') => (
    <FormTextField
      control={control}
      name={name}
      label={t(`settings.branding.${color}`)}
      helper={t(`settings.branding.${color}Helper`)}
      autoCapitalize="characters"
      autoCorrect={false}
      editable={editable}
      ltr
    />
  );
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{t('settings.branding.intro')}</AppText>
      {field('primary_color', 'primary')}
      {field('secondary_color', 'secondary')}
      {unreadable.length > 0 && (
        <NoticeCard
          tone="warning"
          title={t('settings.branding.unreadableTitle')}
          message={unreadable.join('\n')}
        />
      )}
      <FormSection title={t('settings.branding.preview')}>
        <BrandPreview branding={draft} />
      </FormSection>
    </FormScreen>
  );
}
