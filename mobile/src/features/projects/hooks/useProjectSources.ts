import { useMemo } from 'react';

import { useRecordOption } from '@/hooks/useRecordOption';

import type { ProjectListItem } from '../api/projectsApi';
import { categories, projects } from './useProjectQueries';

/** The types of projects in use, to pick from. */
export function useCategorySource() {
  const toOption = useRecordOption();
  return useMemo(() => categories.source(toOption, { status: 'active' }), [toOption]);
}

// A role isn't given over a project that is over (D-139).
const GOING_ON = ['planning', 'active', 'on_hold', 'completed'] as const;

const toOption = (item: ProjectListItem) => ({
  id: item.id,
  label: item.name,
  description: item.number,
});

/** The projects that aren't closed or cancelled, by name and number. */
export function useProjectSource() {
  return useMemo(() => projects.source(toOption, { status: GOING_ON }), []);
}

/** A project's name, for whoever may see it; null while it loads, or when they may not. */
export function useProjectName(projectId: string | null) {
  return projects.useOne(projectId, projectId !== null).data?.name ?? null;
}
