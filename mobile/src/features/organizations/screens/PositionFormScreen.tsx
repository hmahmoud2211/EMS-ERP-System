import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormScreen, FormTextField } from '@/components';

import { CodeAndNames } from '../components/CodeAndNames';
import { usePositionFormScreen } from '../hooks/usePositionFormScreen';

/** A new job position, or a position: the route says which (`/new` or `/[positionId]`). */
export function PositionFormScreen() {
  const { t } = useTranslation();
  const { control, departments, departmentLabel, ...screen } = usePositionFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames
        control={control}
        english="title_en"
        arabic="title_ar"
        labels={{
          english: t('organizations.positions.titleEn'),
          arabic: t('organizations.positions.titleAr'),
        }}
      />
      <FormTextField
        control={control}
        name="grade"
        label={t('organizations.positions.grade')}
        autoComplete="off"
      />
      <FormRecordPicker
        control={control}
        name="department_id"
        label={t('organizations.positions.department')}
        helper={t('organizations.positions.departmentHelper')}
        source={departments}
        valueLabel={departmentLabel}
        clearable
      />
    </FormScreen>
  );
}
