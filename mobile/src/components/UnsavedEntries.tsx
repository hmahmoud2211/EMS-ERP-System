import { useDiscardGuard } from '@/hooks/useDiscardGuard';

/**
 * Asks before the screen is left, while it is drawn: a form draws it for as long as it has entries
 * that weren't sent (`useApiForm`'s `unsaved`). `FormScreen` does so itself.
 */
export function UnsavedEntries() {
  useDiscardGuard(true);
  return null;
}
