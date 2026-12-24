import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormRadioGroup, FormScreen } from '@/components';

import { useUnitFormScreen } from '../hooks/useUnitFormScreen';

/** A new unit of measure, or one: the route says which (`/new` or `/[unitId]`). */
export function UnitFormScreen() {
  const { t } = useTranslation();
  const { screen, control, editing, places } = useUnitFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormRadioGroup
        control={control}
        name="decimal_places"
        label={t('inventory.units.counted')}
        helper={t(editing ? 'inventory.units.countedLocked' : 'inventory.units.countedHelper')}
        options={places}
        disabled={editing}
      />
    </FormScreen>
  );
}
