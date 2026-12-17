import { usePreventRemove } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { useConfirm } from './useConfirm';

// What lets each form with unsaved entries go, the one on top last.
const asking: (() => void)[] = [];

/** Lets the form on top go without asking, as what it edits is gone, such as after Delete. Called
 * before navigating on. */
export const leaveWithoutAsking = () => asking.at(-1)?.();

/**
 * Asks before a form is left with `unsaved` entries, whichever way: the header's back button, a
 * swipe, or Android's. Returns what lets the screen go, called once they are sent and before
 * navigating on. `FormScreen` has it already (`UnsavedEntries`).
 */
export function useDiscardGuard(unsaved: boolean): () => void {
  const { t } = useTranslation();
  const confirm = useConfirm();
  const [released, setReleased] = useState(false);
  const asks = unsaved && !released;
  const release = usePreventRemove(asks, ({ repeat }) => {
    const ask = confirm({
      title: t('forms.discardTitle'),
      message: t('forms.discardMessage'),
      confirmLabel: t('forms.discard'),
      destructive: true,
    });
    void ask.then((leaving) => {
      if (!leaving) return;
      setReleased(true);
      repeat();
    });
  });
  const letGo = useCallback(() => {
    setReleased(true);
    release();
  }, [release]);
  useEffect(() => {
    if (!asks) return;
    asking.push(letGo);
    return () => void asking.splice(asking.indexOf(letGo), 1);
  }, [asks, letGo]);
  return letGo;
}
