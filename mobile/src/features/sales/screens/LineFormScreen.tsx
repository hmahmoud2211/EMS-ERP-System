import { FormScreen } from '@/components';

import { LineFields } from '../components/LineFields';
import { useLineFormScreen } from '../hooks/useLineFormScreen';

/** A line of a bill of quantities, new in a section or one to change. */
export function LineFormScreen() {
  const { screen, fields } = useLineFormScreen();
  return (
    <FormScreen {...screen}>
      <LineFields {...fields} />
    </FormScreen>
  );
}
