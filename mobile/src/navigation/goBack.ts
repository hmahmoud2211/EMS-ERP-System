import { type Href, router } from 'expo-router';

/** Back to the screen before, such as once a form is saved. Opened from a link, a screen has
 * none: then to `fallback`, if it has one. */
export function goBack(fallback?: Href) {
  if (router.canGoBack()) router.back();
  else if (fallback !== undefined) router.replace(fallback);
}
