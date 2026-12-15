import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppButton, AppText, BottomSheet, FormDateField, FormErrorMessage } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { createStyles } from '@/theme';
import { useApiForm } from '@/validation/useApiForm';

import { createEndEmploymentSchema } from '../schemas/employmentSchemas';

export interface EndEmploymentSheetProps {
  name: string;
  /** The joining day: the last day can't be before it. */
  joinedOn: string;
  visible: boolean;
  onClose: () => void;
  /** Ends the employment on the day; closes the sheet once it worked. */
  onEnd: (leftOn: string) => Promise<void>;
}

/** Ending an employment needs its last day (`EndEmploymentRequest`). */
export function EndEmploymentSheet({
  name,
  joinedOn,
  visible,
  onClose,
  onEnd,
}: EndEmploymentSheetProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { form, formError, submitWith } = useApiForm({
    schema: createEndEmploymentSchema,
    defaultValues: { left_on: null },
    apiFields: ['left_on'],
  });
  const { reset } = form;
  useEffect(() => {
    if (!visible) reset();
  }, [visible, reset]);
  const submit = submitWith(({ left_on }) => onEnd(left_on ?? ''), isStepUpCancelled);
  return (
    <BottomSheet visible={visible} onClose={onClose} title={t('employees.end.title', { name })}>
      <View style={styles.body}>
        <AppText>{t('employees.end.message')}</AppText>
        <FormDateField
          control={form.control}
          name="left_on"
          label={t('employees.fields.leftOn')}
          minimumDate={joinedOn}
          required
        />
        {formError ? <FormErrorMessage message={formError} /> : null}
        <AppButton
          label={t('employees.actions.end')}
          onPress={() => void submit()}
          loading={form.formState.isSubmitting}
          variant="destructive"
        />
      </View>
    </BottomSheet>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  body: { gap: spacing.md, paddingHorizontal: spacing.lg, paddingBottom: spacing.lg },
}));
