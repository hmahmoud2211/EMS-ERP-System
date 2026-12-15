import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { BottomSheet } from './BottomSheet';
import { ChoiceButton } from './ChoiceButton';
import type { RecordOption, RecordSource } from '@/api';

import { RecordPickerList } from './RecordPickerList';

export interface RecordPickerProps<Item> {
  /** Translated; also the sheet's title. */
  label: string;
  /** The chosen record's id. */
  value: string | null;
  /** The chosen record's name when the form opens, such as an edited record's department. */
  valueLabel?: string | null;
  source: RecordSource<Item>;
  onChange: (option: RecordOption | null) => void;
  /** Offers "None", for an optional choice. */
  clearable?: boolean;
  placeholder?: string;
  invalid?: boolean;
  disabled?: boolean;
  /** Read out as "Label, required". */
  required?: boolean;
}

/**
 * A field that picks one record from an API list too long for `SelectField`, such as a
 * department or a manager: a sheet with search and paging, loaded only while it is open.
 */
export function RecordPicker<Item>({
  label,
  value,
  valueLabel,
  source,
  onChange,
  clearable = false,
  placeholder,
  invalid = false,
  disabled = false,
  required = false,
}: RecordPickerProps<Item>) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const [picked, setPicked] = useState<RecordOption | null>(null);
  const shown =
    value === null
      ? (placeholder ?? t('forms.nothingChosen'))
      : picked?.id === value
        ? picked.label
        : (valueLabel ?? t('forms.chosen'));
  const name = required ? t('forms.requiredLabel', { label }) : label;
  const choose = (option: RecordOption | null) => {
    setOpen(false);
    setPicked(option);
    onChange(option);
  };
  return (
    <>
      <ChoiceButton
        shown={shown}
        chosen={value !== null}
        accessibilityLabel={t('forms.selectLabel', { label: name, value: shown })}
        onPress={() => setOpen(true)}
        expanded={open}
        invalid={invalid}
        disabled={disabled}
      />
      <BottomSheet visible={open} onClose={() => setOpen(false)} title={label}>
        {open && (
          <RecordPickerList
            source={source}
            chosen={value === null ? [] : [value]}
            clearable={clearable}
            onChoose={choose}
          />
        )}
      </BottomSheet>
    </>
  );
}
