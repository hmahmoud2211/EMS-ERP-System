import { CodeAndNames, FormScreen } from '@/components';

import { useCategoryFormScreen } from '../hooks/useCategoryScreens';

/** A new type of project, or one: the route says which (`/new` or `/[categoryId]`). */
export function ProjectCategoryFormScreen() {
  const { screen, control } = useCategoryFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
    </FormScreen>
  );
}
