import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormRecordPicker, FormScreen } from '@/components';

import { useCostCenterFormScreen } from '../hooks/useCostCenterFormScreen';

/** A new cost center, or one: the route says which (`/new` or `/[costCenterId]`). */
export function CostCenterFormScreen() {
  const { t } = useTranslation();
  const { screen, control, parents, parentLabel } = useCostCenterFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormRecordPicker
        control={control}
        name="parent_id"
        label={t('organizations.costCenters.parent')}
        helper={t('organizations.costCenters.parentHelper')}
        source={parents}
        valueLabel={parentLabel}
        clearable
      />
    </FormScreen>
  );
}
