import { type ReactNode, type Ref, type RefObject, useImperativeHandle, useRef } from 'react';
import { type HostInstance, View } from 'react-native';

import { useBringIntoView } from '@/hooks/useBringIntoView';
import { createStyles } from '@/theme';

/** What React Hook Form calls on the first field it finds wrong. */
export interface FormFieldHandle {
  focus: () => void;
}

export interface FormFieldAnchorProps {
  /** React Hook Form's `field.ref`. */
  ref?: Ref<FormFieldHandle>;
  /** The text input inside, which takes the keyboard's focus too. */
  input?: RefObject<FormFieldHandle | null>;
  children: ReactNode;
}

/**
 * Around a form field, whatever its control: when Save finds it wrong, it comes into view. Only
 * text inputs can take the focus, so a choice or a date out of view would leave Save silent.
 */
export function FormFieldAnchor({ ref, input, children }: FormFieldAnchorProps) {
  const styles = useStyles();
  const view = useRef<HostInstance>(null);
  const bringIntoView = useBringIntoView();
  useImperativeHandle(
    ref,
    () => ({
      focus: () => {
        if (view.current) bringIntoView(view.current);
        input?.current?.focus();
      },
    }),
    [bringIntoView, input],
  );
  return (
    <View ref={view} style={styles.field}>
      {children}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  field: { gap: spacing.xs },
}));
