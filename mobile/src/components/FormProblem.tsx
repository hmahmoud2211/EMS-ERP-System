import { useEffect, useRef } from 'react';
import { type HostInstance, View } from 'react-native';

import { useBringIntoView } from '@/hooks/useBringIntoView';

import { FormErrorMessage } from './FormErrorMessage';

export interface FormProblemProps {
  /** Translated: the API's error that names no field (API_CONVENTIONS §7). */
  message: string | null | undefined;
}

/**
 * Why a form wasn't saved, after its fields (`FormScreen`, `StepsScreen`). Save stays in reach all
 * along a form, so the message comes into view when it appears.
 */
export function FormProblem({ message }: FormProblemProps) {
  const view = useRef<HostInstance>(null);
  const bringIntoView = useBringIntoView();
  useEffect(() => {
    if (message && view.current) bringIntoView(view.current);
  }, [message, bringIntoView]);
  if (!message) return null;
  return (
    <View ref={view}>
      <FormErrorMessage message={message} />
    </View>
  );
}
