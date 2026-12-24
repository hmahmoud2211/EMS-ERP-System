import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormRecordPicker, FormScreen } from '@/components';

import { useCategoryFormScreen } from '../hooks/useCategoryFormScreen';

/** A new product category, or one: the route says which (`/new` or `/[categoryId]`). */
export function CategoryFormScreen() {
  const { t } = useTranslation();
  const { screen, control, parents, parentLabel } = useCategoryFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormRecordPicker
        control={control}
        name="parent_id"
        label={t('inventory.categories.parent')}
        helper={t('inventory.categories.parentHelper')}
        source={parents}
        valueLabel={parentLabel}
        clearable
      />
    </FormScreen>
  );
}
