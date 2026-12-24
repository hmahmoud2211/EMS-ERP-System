import { useState } from 'react';

import type { RecordOption } from '@/api';

import { categoryBranch } from '../utils/categoryBranch';
import { categories, useCatalogueSources } from './useCatalogueQueries';

/** The products of one category and of those under it. */
export function useCategoryFilter(enabled: boolean) {
  const source = useCatalogueSources().categories;
  const [category, setCategory] = useState<RecordOption | null>(null);
  const tree = categories.useAll(enabled && category !== null);
  return {
    picker: {
      source,
      value: category?.id ?? null,
      valueLabel: category?.label,
      onChange: setCategory,
    },
    // Until the tree is here, only the category's own.
    filters: category
      ? { category_id: categoryBranch(tree.data ?? [], category.id).join(',') }
      : {},
    filtered: category !== null,
    clear: () => setCategory(null),
  };
}
