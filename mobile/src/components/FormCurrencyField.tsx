import { useRef } from 'react';
import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { type TextInputInstance, View } from 'react-native';

import { createStyles } from '@/theme';
import { nestedErrorMessage } from '@/validation/nestedError';

import { AppText } from './AppText';
import { AppTextInput } from './AppTextInput';
import { FormFieldFrame } from './FormFieldFrame';
import { SelectField } from './SelectField';

/** An amount as typed, with its ISO 4217 currency code. */
export interface MoneyInput {
  amount: string;
  currency: string;
}

export interface FormCurrencyFieldProps<Values extends FieldValues> {
  control: Control<Values>;
  /** A field holding a `MoneyInput`. */
  name: Path<Values>;
  /** Translated. */
  label: string;
  /** The codes that may be chosen; with one, it is shown rather than chosen. */
  currencies: readonly string[];
  required?: boolean;
  helper?: string;
  disabled?: boolean;
}

/**
 * A React Hook Form amount of money: the amount as a decimal string, never a float (Rule §13),
 * and its currency. Errors on either part show under the field.
 */
export function FormCurrencyField<Values extends FieldValues>({
  control,
  name,
  label,
  currencies,
  required = false,
  helper,
  disabled = false,
}: FormCurrencyFieldProps<Values>) {
  const { t } = useTranslation();
  const input = useRef<TextInputInstance>(null);
  const styles = useStyles();
  const named = required ? t('forms.requiredLabel', { label }) : label;
  return (
    <Controller
      control={control}
      name={name}
      render={({ field, fieldState: { error } }) => {
        const money: MoneyInput = { amount: '', currency: currencies[0] ?? '', ...field.value };
        const message = nestedErrorMessage(error);
        const change = (part: Partial<MoneyInput>) => field.onChange({ ...money, ...part });
        return (
          <FormFieldFrame
            ref={field.ref}
            input={input}
            label={label}
            required={required}
            error={message}
            helper={helper}
          >
            <View style={styles.row}>
              <AppTextInput
                ref={input}
                value={money.amount}
                onChangeText={(amount) => change({ amount })}
                onBlur={field.onBlur}
                keyboardType="decimal-pad"
                ltr
                editable={!disabled}
                invalid={message !== undefined}
                accessibilityLabel={t('forms.amount', { label: named })}
                style={styles.amount}
              />
              {currencies.length > 1 ? (
                <View style={styles.currency}>
                  <SelectField
                    label={t('forms.currency', { label })}
                    value={money.currency || null}
                    placeholder={t('forms.noCurrency')}
                    options={currencies.map((code) => ({ value: code, label: code }))}
                    onChange={(currency) => {
                      change({ currency });
                      field.onBlur();
                    }}
                    disabled={disabled}
                  />
                </View>
              ) : (
                <AppText variant="bodyStrong">{money.currency}</AppText>
              )}
            </View>
          </FormFieldFrame>
        );
      }}
    />
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  // Proportions, not sizes. The choice has room for the word that stands there until it is made.
  amount: { flex: 3 },
  currency: { flex: 2 },
}));
