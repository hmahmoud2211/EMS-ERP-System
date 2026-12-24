import { CodeAndNames, FormScreen } from '@/components';

import { useSupplierCategoryFormScreen } from '../hooks/useSupplierCategoryFormScreen';

/** A new category of suppliers, or one: the route says which (`/new` or `/[categoryId]`). */
export function SupplierCategoryFormScreen() {
  const { screen, control } = useSupplierCategoryFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
    </FormScreen>
  );
}
