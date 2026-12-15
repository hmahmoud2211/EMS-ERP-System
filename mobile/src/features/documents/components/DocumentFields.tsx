import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import type { RecordSource } from '@/api';
import {
  FormDateField,
  FormFileUpload,
  FormRecordPicker,
  FormSelect,
  FormTextField,
  type SelectOption,
} from '@/components';

import type { CategoryRead, Confidentiality, FolderListItem } from '../api/documentsApi';
import type { DocumentValues } from '../schemas/documentSchemas';

export interface DocumentFieldsProps<Person> {
  control: Control<DocumentValues>;
  isNew: boolean;
  levels: SelectOption<Confidentiality>[];
  folders: RecordSource<FolderListItem>;
  folderLabel: string | null;
  categories: RecordSource<CategoryRead>;
  categoryLabel: string | null;
  people: RecordSource<Person>;
  ownerLabel: string | null;
  canChangeOwner: boolean;
}

/** A document's fields: its file when it is new, then what describes it and who may read it. */
export function DocumentFields<Person>({ control, ...props }: DocumentFieldsProps<Person>) {
  const { t } = useTranslation();
  return (
    <>
      {props.isNew && (
        <FormFileUpload
          control={control}
          name="file_id"
          label={t('documents.fields.file')}
          purpose="documents.version"
          required
        />
      )}
      <FormTextField control={control} name="title" label={t('documents.fields.title')} required />
      <FormTextField
        control={control}
        name="description"
        label={t('documents.fields.description')}
        multiline
      />
      <FormRecordPicker
        control={control}
        name="folder_id"
        label={t('documents.fields.folder')}
        source={props.folders}
        valueLabel={props.folderLabel}
        clearable
      />
      <FormRecordPicker
        control={control}
        name="category_id"
        label={t('documents.fields.category')}
        source={props.categories}
        valueLabel={props.categoryLabel}
        clearable
      />
      <FormSelect
        control={control}
        name="confidentiality"
        label={t('documents.fields.level')}
        options={props.levels}
        required
      />
      <FormTextField
        control={control}
        name="tags"
        label={t('documents.fields.tags')}
        helper={t('documents.tagsHelper')}
        autoCapitalize="none"
      />
      <FormDateField
        control={control}
        name="expires_on"
        label={t('documents.fields.expires')}
        clearable
      />
      <FormTextField
        control={control}
        name="remind_days_before"
        label={t('documents.fields.remindDays')}
        helper={t('documents.remindHelper')}
        keyboardType="number-pad"
        ltr
      />
      {props.canChangeOwner && (
        <FormRecordPicker
          control={control}
          name="owner_user_id"
          label={t('documents.fields.owner')}
          helper={t('documents.ownerHelper')}
          source={props.people}
          valueLabel={props.ownerLabel}
          required
        />
      )}
    </>
  );
}
