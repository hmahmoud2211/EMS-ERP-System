import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppButton, AppText, BottomSheet, FormErrorMessage, FormTextField } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { createStyles } from '@/theme';
import { useApiForm } from '@/validation/useApiForm';

import { createSuspendSchema } from '../schemas/userFormSchemas';

export interface SuspendUserSheetProps {
  name: string;
  visible: boolean;
  onClose: () => void;
  /** Suspends with the reason; closes the sheet once it worked. */
  onSuspend: (reason: string) => Promise<void>;
}

/** Suspending needs a reason, kept with the account (`SuspendUserRequest`). */
export function SuspendUserSheet({ name, visible, onClose, onSuspend }: SuspendUserSheetProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { form, formError, submitWith } = useApiForm({
    schema: createSuspendSchema,
    defaultValues: { reason: '' },
    apiFields: ['reason'],
  });
  const { reset } = form;
  useEffect(() => {
    if (!visible) reset();
  }, [visible, reset]);
  const submit = submitWith(({ reason }) => onSuspend(reason), isStepUpCancelled);
  return (
    <BottomSheet visible={visible} onClose={onClose} title={t('users.suspend.title', { name })}>
      <View style={styles.body}>
        <AppText>{t('users.suspend.message')}</AppText>
        <FormTextField
          control={form.control}
          name="reason"
          label={t('users.suspend.reason')}
          helper={t('users.suspend.reasonHelper')}
          required
          multiline
        />
        {formError ? <FormErrorMessage message={formError} /> : null}
        <AppButton
          label={t('users.actions.suspend')}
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
