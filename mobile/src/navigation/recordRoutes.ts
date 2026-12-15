import type { Href } from 'expo-router';

import { ROUTES } from '@/config/routes';

/**
 * Where a record that another module names by its type opens, such as the document an approval
 * is about. A type with no page of its own gives null.
 */
export function recordRoute(entityType: string, id: string): Href | null {
  switch (entityType) {
    case 'documents.document':
      return { pathname: ROUTES.document, params: { documentId: id } };
    default:
      return null;
  }
}
