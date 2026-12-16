import { usePreventRemove } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { useConfirm } from './useConfirm';

/**
 * Asks before a long form is left with `unsaved` entries, whichever way: the header's back
 * button, a swipe, or Android's. Returns what lets the screen go, called once they are sent and
 * before navigating on.
 */
export function useDiscardGuard(unsaved: boolean): () => void {
  const { t } = useTranslation();
  const confirm = useConfirm();
  const [released, setReleased] = useState(false);
  const release = usePreventRemove(unsaved && !released, ({ repeat }) => {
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
  return () => {
    setReleased(true);
    release();
  };
}
