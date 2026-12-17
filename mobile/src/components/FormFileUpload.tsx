import { useState } from 'react';
import { type Control, type FieldValues, type Path, useController } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { usePickFiles } from '@/hooks/usePickFiles';
import { useUploads } from '@/hooks/useUploads';
import { createStyles } from '@/theme';
import { isUploadList } from '@/utils/uploads';
import { nestedErrorMessage } from '@/validation/nestedError';

import { AddFileSheet } from './AddFileSheet';
import { AppButton } from './AppButton';
import { FormFieldFrame } from './FormFieldFrame';
import { UploadRow } from './UploadRow';

export interface FormFileUploadProps<Values extends FieldValues> {
  control: Control<Values>;
  /** A field holding `UploadItem`s; `uploadedIds` gives what the API takes. */
  name: Path<Values>;
  /** Translated. */
  label: string;
  /** What the files are for, such as `documents.version`: it decides the types allowed. */
  purpose: string;
  maxFiles?: number;
  /** For what is never a photo, such as a spreadsheet: straight to the device's files. */
  filesOnly?: boolean;
  required?: boolean;
  helper?: string;
  disabled?: boolean;
}

/**
 * A React Hook Form field of files (DESIGN_SYSTEM §9, D-092): each is uploaded as soon as it is
 * chosen, with its progress, and the form sends only their ids.
 */
export function FormFileUpload<Values extends FieldValues>({
  control,
  name,
  label,
  purpose,
  maxFiles = 1,
  filesOnly = false,
  required = false,
  helper,
  disabled = false,
}: FormFileUploadProps<Values>) {
  const { t } = useTranslation();
  const styles = useStyles();
  const [adding, setAdding] = useState(false);
  const { field, fieldState } = useController({ control, name });
  const { ref, onChange } = field;
  const value: unknown = field.value;
  const items = isUploadList(value) ? value : [];
  const uploads = useUploads(purpose, items, onChange);
  const left = maxFiles - items.length;
  const pick = usePickFiles(left);
  const add = async () => {
    const files = await pick('files');
    if (files !== null && files.length > 0) uploads.add(files);
  };
  return (
    <FormFieldFrame
      ref={ref}
      label={label}
      required={required}
      error={nestedErrorMessage(fieldState.error)}
      helper={helper}
    >
      <View style={styles.field}>
        {items.map((item) => (
          <UploadRow
            key={item.key}
            item={item}
            progress={uploads.progress[item.key] ?? 0}
            disabled={disabled}
            onRetry={() => uploads.retry(item.key)}
            onRemove={() => uploads.remove(item.key)}
          />
        ))}
        {left > 0 && (
          <AppButton
            label={t('files.add')}
            accessibilityLabel={t('files.addTo', { label })}
            icon="upload-outline"
            onPress={() => (filesOnly ? void add() : setAdding(true))}
            variant="secondary"
            disabled={disabled}
          />
        )}
      </View>
      <AddFileSheet
        visible={adding}
        onClose={() => setAdding(false)}
        limit={left}
        onPicked={uploads.add}
      />
    </FormFieldFrame>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  field: { gap: spacing.sm },
}));
