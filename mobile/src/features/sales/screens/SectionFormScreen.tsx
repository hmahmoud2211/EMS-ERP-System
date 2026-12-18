import { useTranslation } from 'react-i18next';

import { FormScreen, FormSelect, FormTextField } from '@/components';

import { useSectionFormScreen } from '../hooks/useSectionFormScreen';

/** A section of a bill of quantities, such as "Field instruments": its title and its place. */
export function SectionFormScreen() {
  const { t } = useTranslation();
  const { screen, control, positions } = useSectionFormScreen();
  return (
    <FormScreen {...screen}>
      <FormTextField
        control={control}
        name="title"
        label={t('sales.sections.fields.title')}
        helper={t('sales.sections.fields.titleHelper')}
        required
      />
      {positions.length > 1 && (
        <FormSelect
          control={control}
          name="position"
          label={t('sales.fields.position')}
          options={positions}
        />
      )}
    </FormScreen>
  );
}
