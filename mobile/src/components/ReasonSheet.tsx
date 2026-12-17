import type { TFunction } from 'i18next';
import { useCallback, useEffect } from 'react';
import { View } from 'react-native';
import { z } from 'zod';

import { isStepUpCancelled } from '@/hooks/useStepUp';
import { createStyles } from '@/theme';
import { optionalText, orNull, requiredText } from '@/validation/fields';
import { useApiForm } from '@/validation/useApiForm';

import { AppButton } from './AppButton';
import { AppText } from './AppText';
import { BottomSheet } from './BottomSheet';
import { FormErrorMessage } from './FormErrorMessage';
import { FormTextField } from './FormTextField';

export interface ReasonSheetProps {
  visible: boolean;
  onClose: () => void;
  /** Translated, as a question: "Reject this request?" */
  title: string;
  /** Translated: what happens, and who reads the reason. */
  message?: string;
  /** The field's label, such as "Reason" or "Comment". */
  label: string;
  /** Whether the reason must be filled in. */
  required?: boolean;
  /** The most characters that the API takes; 2000 unless given. */
  maxLength?: number;
  /** A verb for the action: "Reject". */
  confirmLabel: string;
  destructive?: boolean;
  /** Sends the action with the trimmed text, or null; the caller closes the sheet once it worked. */
  onSubmit: (text: string | null) => Promise<void>;
}

const MAX_LENGTH = 2000;

/** A sheet for an action that takes a reason or a comment, such as rejecting a request. */
export function ReasonSheet({
  visible,
  onClose,
  title,
  message,
  label,
  required = false,
  maxLength = MAX_LENGTH,
  confirmLabel,
  destructive = false,
  onSubmit,
}: ReasonSheetProps) {
  const styles = useStyles();
  const schema = useCallback(
    (translate: TFunction) => {
      const text = required
        ? requiredText(translate, maxLength)
        : optionalText(translate, maxLength);
      return z.object({ text });
    },
    [required, maxLength],
  );
  const { form, formError, submitWith } = useApiForm({
    schema,
    defaultValues: { text: '' },
    apiFields: [],
  });
  const { reset } = form;
  useEffect(() => {
    if (!visible) reset();
  }, [visible, reset]);
  const submit = submitWith(({ text }) => onSubmit(orNull(text)), isStepUpCancelled);
  return (
    <BottomSheet visible={visible} onClose={onClose} title={title}>
      <View style={styles.body}>
        {message ? <AppText>{message}</AppText> : null}
        <FormTextField
          control={form.control}
          name="text"
          label={label}
          required={required}
          multiline
        />
        {formError ? <FormErrorMessage message={formError} /> : null}
        <AppButton
          label={confirmLabel}
          onPress={() => void submit()}
          loading={form.formState.isSubmitting}
          variant={destructive ? 'destructive' : 'primary'}
        />
      </View>
    </BottomSheet>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  body: { gap: spacing.md, paddingHorizontal: spacing.lg, paddingBottom: spacing.lg },
}));
