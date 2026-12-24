import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormScreen, FormSwitch } from '@/components';

import { useBinFormScreen } from '../hooks/useBinFormScreen';

/** A new bin, or one: the route says which (`/new` or `/[binId]`). */
export function BinFormScreen() {
  const { t } = useTranslation();
  const { screen, control, editing } = useBinFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormSwitch
        control={control}
        name="holds_damaged"
        label={t('inventory.bins.holdsDamaged')}
        description={t('inventory.bins.holdsDamagedHelper')}
        disabled={editing}
      />
    </FormScreen>
  );
}
