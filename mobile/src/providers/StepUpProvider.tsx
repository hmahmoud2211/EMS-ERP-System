import { useMutation } from '@tanstack/react-query';
import { type ReactNode, useCallback, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage, stepUpApi } from '@/api';
import { StepUpSheet, type StepUpSecret } from '@/components';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { needsStepUp, type StepUp, StepUpCancelledError, StepUpContext } from '@/hooks/useStepUp';

interface Waiting {
  resolve: () => void;
  reject: (error: Error) => void;
}

/**
 * One step-up sheet for the whole app (SECURITY §3.8): any action the API refuses with
 * `reauthentication_required` waits here for the password or a code, then runs once more.
 */
export function StepUpProvider({ children }: { children: ReactNode }) {
  const { t } = useTranslation();
  const codeAllowed = useBootstrapQuery().data?.user.mfa_enabled ?? false;
  const waiting = useRef<Waiting | null>(null);
  const [visible, setVisible] = useState(false);
  // The password never stays in the mutation cache.
  const confirm = useMutation({ mutationFn: stepUpApi.reauthenticate, gcTime: 0 });
  const { reset } = confirm;

  const close = useCallback(() => {
    setVisible(false);
    reset();
    waiting.current = null;
  }, [reset]);

  const run = useCallback(async <Result,>(action: () => Promise<Result>): Promise<Result> => {
    try {
      return await action();
    } catch (error) {
      if (!needsStepUp(error)) throw error;
      await new Promise<void>((resolve, reject) => {
        waiting.current = { resolve, reject };
        setVisible(true);
      });
      return action();
    }
  }, []);

  const submit = (secret: StepUpSecret) =>
    confirm.mutate(secret, {
      onSuccess: () => {
        const done = waiting.current;
        close();
        done?.resolve();
      },
    });
  const cancel = () => {
    const done = waiting.current;
    close();
    done?.reject(new StepUpCancelledError());
  };

  const value = useMemo<StepUp>(() => ({ run }), [run]);
  return (
    <StepUpContext.Provider value={value}>
      {children}
      <StepUpSheet
        visible={visible}
        codeAllowed={codeAllowed}
        submitting={confirm.isPending}
        error={confirm.error ? apiErrorMessage(confirm.error, t) : null}
        onSubmit={submit}
        onCancel={cancel}
      />
    </StepUpContext.Provider>
  );
}
