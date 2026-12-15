import type { DepartmentRead } from '../api/structureApi';

export interface TreeRow {
  department: DepartmentRead;
  depth: number;
  hasChildren: boolean;
  expanded: boolean;
}

/**
 * The departments as an outline, in the list's order: each under its parent, and a collapsed
 * one without what's under it. One whose parent isn't in the list shows at the top.
 */
export function departmentTree(
  departments: readonly DepartmentRead[],
  collapsed: ReadonlySet<string>,
): TreeRow[] {
  const ids = new Set(departments.map((department) => department.id));
  const children = new Map<string | null, DepartmentRead[]>();
  for (const department of departments) {
    const parent = department.parent && ids.has(department.parent.id) ? department.parent.id : null;
    children.set(parent, [...(children.get(parent) ?? []), department]);
  }
  const rows: TreeRow[] = [];
  const seen = new Set<string>();
  const visit = (department: DepartmentRead, depth: number) => {
    // A cycle can't be saved (the API refuses it), but never loop on one.
    if (seen.has(department.id)) return;
    seen.add(department.id);
    const below = children.get(department.id) ?? [];
    const expanded = !collapsed.has(department.id);
    rows.push({ department, depth, hasChildren: below.length > 0, expanded });
    if (expanded) for (const child of below) visit(child, depth + 1);
  };
  for (const root of children.get(null) ?? []) visit(root, 0);
  return rows;
}

/** The departments whose code or names contain the term, as a flat list. */
export function matchingDepartments(
  departments: readonly DepartmentRead[],
  term: string,
): TreeRow[] {
  const needle = term.trim().toLocaleLowerCase();
  return departments
    .filter((department) =>
      [department.code, department.name_en, department.name_ar].some((text) =>
        text?.toLocaleLowerCase().includes(needle),
      ),
    )
    .map((department) => ({ department, depth: 0, hasChildren: false, expanded: false }));
}
