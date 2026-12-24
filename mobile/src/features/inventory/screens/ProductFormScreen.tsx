import { FormScreen } from '@/components';

import { ProductFields } from '../components/ProductFields';
import { SpecificationRows } from '../components/SpecificationRows';
import { useProductFormScreen } from '../hooks/useProductFormScreen';

/** A new product, or a product's details: the route says which (`/new` or `/edit`). */
export function ProductFormScreen() {
  const { screen, control, fields } = useProductFormScreen();
  return (
    <FormScreen {...screen}>
      <ProductFields {...fields} />
      <SpecificationRows control={control} />
    </FormScreen>
  );
}
