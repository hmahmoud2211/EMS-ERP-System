import { CodeAndNames, FormScreen } from '@/components';

import { useActivityFormScreen } from '../hooks/useActivityFormScreen';

/** An activity: its code and its names. */
export function ActivityFormScreen() {
  const { screen, control } = useActivityFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
    </FormScreen>
  );
}
