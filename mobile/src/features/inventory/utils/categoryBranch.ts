import type { CategoryRead } from '../api/catalogueApi';

/** A category's id and those of every one under it: what a user means by "in this category". */
export function categoryBranch(
  all: readonly Pick<CategoryRead, 'id' | 'parent_id'>[],
  id: string,
): string[] {
  const found = new Set([id]);
  // A set visits what is added to it on the way, so this reaches every level.
  for (const parent of found) {
    for (const category of all) if (category.parent_id === parent) found.add(category.id);
  }
  return [...found];
}
