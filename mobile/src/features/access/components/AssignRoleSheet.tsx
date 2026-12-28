import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import {
  AppButton,
  BottomSheet,
  FormErrorMessage,
  FormRecordPicker,
  FormSelect,
} from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { createStyles } from '@/theme';
import { useApiForm } from '@/validation/useApiForm';

import { useRoleSource } from '../hooks/useAccessQueries';
import { useAssignmentPlaces } from '../hooks/useAssignmentPlaces';
import { type AssignRoleValues, createAssignRoleSchema } from '../schemas/assignRoleSchema';
import { PlacePicker } from './PlacePicker';

const EMPTY: AssignRoleValues = { role_id: null, scope_type: 'organization', scope_id: null };

export interface AssignRoleSheetProps {
  visible: boolean;
  onClose: () => void;
  /** Assigns the role; closes the sheet once it worked. */
  onAssign: (values: AssignRoleValues) => Promise<void>;
}

/** A role for the account, here, or in one branch, department, or project (`AssignmentCreate`). */
export function AssignRoleSheet({ visible, onClose, onAssign }: AssignRoleSheetProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const roles = useRoleSource();
  const places = useAssignmentPlaces();
  const { form, formError, submitWith } = useApiForm({
    schema: createAssignRoleSchema,
    defaultValues: EMPTY,
    apiFields: ['role_id', 'scope_type', 'scope_id'],
  });
  const { reset, setValue, control } = form;
  const place = form.watch('scope_type');
  useEffect(() => {
    if (!visible) reset();
  }, [visible, reset]);
  // A branch is no department: another place clears the choice.
  useEffect(() => setValue('scope_id', null), [place, setValue]);
  const submit = submitWith(onAssign, isStepUpCancelled);
  return (
    <BottomSheet visible={visible} onClose={onClose} title={t('access.assignments.assign')}>
      <View style={styles.body}>
        <FormRecordPicker
          control={control}
          name="role_id"
          label={t('access.assignments.role')}
          source={roles}
          required
        />
        <FormSelect
          control={control}
          name="scope_type"
          label={t('access.assignments.where')}
          options={places.map((value) => ({
            value,
            label: t(`access.assignments.places.${value}`),
          }))}
        />
        <PlacePicker control={control} place={place} />
        {formError ? <FormErrorMessage message={formError} /> : null}
        <AppButton
          label={t('access.assignments.submit')}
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
