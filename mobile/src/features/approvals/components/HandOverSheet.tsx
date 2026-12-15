import type { TFunction } from 'i18next';
import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';
import { z } from 'zod';

import {
  AppButton,
  AppText,
  BottomSheet,
  FormErrorMessage,
  FormRecordPicker,
  FormTextField,
} from '@/components';
import { usePeopleSource } from '@/features/employees';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { createStyles } from '@/theme';
import { optionalText, orNull } from '@/validation/fields';
import { useApiForm } from '@/validation/useApiForm';

export interface HandOverSheetProps {
  visible: boolean;
  onClose: () => void;
  /** Translated: "Hand over this task". */
  title: string;
  /** Translated: what handing it over changes. */
  message: string;
  /** A verb: "Hand over" or "Assign". */
  confirmLabel: string;
  /** Hands the task to the chosen person's account; the caller closes the sheet once it worked. */
  onSubmit: (userId: string, comment: string | null) => Promise<void>;
}

const MAX_COMMENT = 2000;

function createHandOverSchema(t: TFunction) {
  return z.object({
    user_id: z
      .string()
      .nullable()
      .refine((id) => id !== null, t('validation.required')),
    comment: optionalText(t, MAX_COMMENT),
  });
}

/** Chooses who decides a task instead: an approver hands over their own, an administrator
 * assigns one that nobody has. */
export function HandOverSheet(props: HandOverSheetProps) {
  const { visible, onClose, title, message, confirmLabel, onSubmit } = props;
  const { t } = useTranslation();
  const styles = useStyles();
  const people = usePeopleSource();
  const { form, formError, submitWith } = useApiForm({
    schema: createHandOverSchema,
    defaultValues: { user_id: null, comment: '' },
    apiFields: ['user_id', 'comment'],
  });
  const { reset } = form;
  useEffect(() => {
    if (!visible) reset();
  }, [visible, reset]);
  const submit = submitWith(
    ({ user_id, comment }) => onSubmit(user_id ?? '', orNull(comment)),
    isStepUpCancelled,
  );
  return (
    <BottomSheet visible={visible} onClose={onClose} title={title}>
      <View style={styles.body}>
        <AppText>{message}</AppText>
        <FormRecordPicker
          control={form.control}
          name="user_id"
          label={t('approvals.fields.person')}
          source={people}
          valueLabel={null}
          required
        />
        <FormTextField
          control={form.control}
          name="comment"
          label={t('approvals.fields.comment')}
          multiline
        />
        {formError ? <FormErrorMessage message={formError} /> : null}
        <AppButton
          label={confirmLabel}
          onPress={() => void submit()}
          loading={form.formState.isSubmitting}
        />
      </View>
    </BottomSheet>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  body: { gap: spacing.md, paddingHorizontal: spacing.lg, paddingBottom: spacing.lg },
}));
