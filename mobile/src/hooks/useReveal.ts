import { useMutation } from '@tanstack/react-query';
import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { AppState } from 'react-native';

import { apiErrorMessage } from '@/api';
import { useToast } from '@/components/AppToast';

import { useConfirm } from './useConfirm';
import { isStepUpCancelled, useStepUp } from './useStepUp';

/**
 * A number that is kept back (SECURITY §7), such as a bank account's, shown in full when somebody
 * asks and confirms, as the API records each time. It is never cached: closing the sheet, or
 * leaving the app, as its switcher keeps a picture of the screen, forgets it.
 *
 * `read` fetches it, and `titleOf` says, translated, which number it is; `sheet` is for a
 * `RevealSheet`.
 */
export function useReveal<What>(
  read: (what: What) => Promise<string | null>,
  titleOf: (what: What | undefined) => string,
) {
  const { t } = useTranslation();
  const toast = useToast();
  const confirm = useConfirm();
  const stepUp = useStepUp();
  const { mutate, data, variables, reset } = useMutation({
    mutationFn: (what: What) => stepUp.run(() => read(what)),
    gcTime: 0,
    onError: (error) => {
      if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
    },
  });
  useEffect(() => {
    const subscription = AppState.addEventListener('change', (state) => {
      if (state !== 'active') reset();
    });
    return () => subscription.remove();
  }, [reset]);
  const ask = async (what: What) => {
    const confirmed = await confirm({
      title: t('reveal.title'),
      message: t('reveal.message'),
      confirmLabel: t('reveal.confirm'),
    });
    if (confirmed) mutate(what);
  };
  return {
    show: (what: What) => void ask(what),
    sheet: { title: titleOf(variables), value: data ?? null, onClose: reset },
  };
}
