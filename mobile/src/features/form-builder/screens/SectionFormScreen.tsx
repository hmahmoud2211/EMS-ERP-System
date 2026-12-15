import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormScreen } from '@/components';

import { useSectionFormScreen } from '../hooks/useSectionFormScreen';

/** A section of a draft form: its title, if it has one, and its place. */
export function SectionFormScreen() {
  const { t } = useTranslation();
  const { screen, control } = useSectionFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames
        control={control}
        code={null}
        english="title_en"
        arabic="title_ar"
        labels={{ english: t('formBuilder.titleEn'), arabic: t('formBuilder.titleAr') }}
      />
    </FormScreen>
  );
}
