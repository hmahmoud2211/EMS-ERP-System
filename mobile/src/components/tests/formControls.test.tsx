import { fireEvent, screen } from '@testing-library/react-native';
import { useEffect } from 'react';
import { type FieldValues, type Path, useForm, type UseFormReturn } from 'react-hook-form';

import {
  AppSwitch,
  DateField,
  FormCurrencyField,
  FormDateRangeField,
  FormSwitch,
  type MoneyInput,
  SelectField,
} from '@/components';
import { formatClockTime } from '@/localization/format';
import { fromClockTime, toClockTime } from '@/utils/clockTime';
import { nestedErrorMessage } from '@/validation/nestedError';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

const COUNTRIES = ['Egypt', 'Kenya', 'Morocco', 'Oman'].map((name) => ({
  value: name.toLowerCase(),
  label: `${name} (synthetic)`,
}));

/** A form whose field `name` has an error from the start, as the API's would land on it. */
function useServerError<Values extends FieldValues>(
  form: UseFormReturn<Values>,
  name: Path<Values>,
  message: string,
) {
  useEffect(() => form.setError(name, { type: 'server', message }), [form, name, message]);
}

describe('SelectField with search', () => {
  it('filters its options as the user types', async () => {
    const onChange = jest.fn();
    await renderWithProviders(
      <SelectField
        label="Country"
        value={null}
        options={COUNTRIES}
        onChange={onChange}
        searchable
      />,
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Country: Not chosen' }));
    await fireEvent.changeText(screen.getByLabelText('Search'), 'OM');

    expect(screen.queryByText('Egypt (synthetic)')).toBeNull();
    await fireEvent.press(screen.getByText('Oman (synthetic)'));
    expect(onChange).toHaveBeenCalledWith('oman');
  });
});

describe('DateField for a time of day', () => {
  it('turns a clock time into the picker’s and back, and shows it in the language', () => {
    expect(toClockTime(fromClockTime('07:05'))).toBe('07:05');
    const context = { language: 'en', digits: 'latn', timeZone: 'Pacific/Honolulu' } as const;
    expect(formatClockTime('07:05', context)).toBe('07:05');
    expect(formatClockTime('07:05', { ...context, digits: 'arab' })).toBe('٠٧:٠٥');
  });

  it('gives back the picked time', async () => {
    const onChange = jest.fn();
    await renderWithProviders(
      <DateField label="Starts at" mode="time" value="09:30" onChange={onChange} />,
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Starts at: 09:30' }));
    await fireEvent(screen.getByTestId('date-field-picker'), 'change', {
      nativeEvent: { timestamp: new Date(2026, 0, 1, 14, 45).getTime(), utcOffset: 0 },
    });
    expect(onChange).toHaveBeenCalledWith('14:45');
  });
});

describe('FormCurrencyField', () => {
  function Form() {
    const form = useForm<{ budget: MoneyInput }>({
      defaultValues: { budget: { amount: '10', currency: 'EGP' } },
    });
    useServerError(form, 'budget.amount', 'Enter 100 or more.');
    return (
      <FormCurrencyField
        control={form.control}
        name="budget"
        label="Budget"
        currencies={['EGP', 'USD']}
        required
      />
    );
  }

  it('offers its currencies, and shows an error on either part', async () => {
    await renderWithProviders(<Form />);
    expect(screen.getByText('Enter 100 or more.')).toBeTruthy();
    expect(screen.getByLabelText('Budget, required: amount').props.value).toBe('10');
    await fireEvent.press(screen.getByRole('button', { name: 'Budget: currency: EGP' }));
    await fireEvent.press(screen.getByText('USD'));
    expect(screen.getByRole('button', { name: 'Budget: currency: USD' })).toBeTruthy();
  });
});

describe('FormDateRangeField', () => {
  function Form() {
    const form = useForm<{ stay: { start: string | null; end: string | null } }>({
      defaultValues: { stay: { start: '2026-03-01', end: null } },
    });
    useServerError(form, 'stay.end', "The end can't be before the start.");
    return <FormDateRangeField control={form.control} name="stay" label="Stay" required />;
  }

  it('reads out each date with its label, and shows the range’s error', async () => {
    await renderWithProviders(<Form />);
    expect(screen.getByRole('button', { name: 'Stay: from, required: 1 Mar 2026' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Stay: to, required: Not chosen' })).toBeTruthy();
    // On the screen, an empty one says which of the two it is.
    expect(screen.getByText('To')).toBeTruthy();
    expect(screen.getByText("The end can't be before the start.")).toBeTruthy();
  });
});

describe('FormSwitch', () => {
  function Form() {
    const form = useForm<{ urgent: boolean }>({ defaultValues: { urgent: false } });
    useServerError(form, 'urgent', 'Tick this box to go on.');
    return <FormSwitch control={form.control} name="urgent" label="Urgent" />;
  }

  it('shows its error under the switch', async () => {
    await renderWithProviders(<Form />);
    expect(screen.getByText('Tick this box to go on.')).toBeTruthy();
  });
});

describe('nestedErrorMessage', () => {
  it('finds the message on the whole value or one of its parts', () => {
    expect(nestedErrorMessage({ message: 'Whole' })).toBe('Whole');
    expect(nestedErrorMessage({ amount: { message: 'Part', ref: {} } })).toBe('Part');
    expect(nestedErrorMessage(undefined)).toBeUndefined();
  });
});

describe('AppSwitch', () => {
  it.each(['field', 'row', 'plain'] as const)('is one named switch as a %s', async (variant) => {
    const onValueChange = jest.fn();
    await renderWithProviders(
      <AppSwitch
        label="Half days"
        description="Leave can start or end at midday."
        value={false}
        onValueChange={onValueChange}
        variant={variant}
      />,
    );
    const control = screen.getByRole('switch', { name: 'Half days' });
    expect(control.props.accessibilityHint).toBe('Leave can start or end at midday.');
    await fireEvent(control, 'valueChange', true);
    expect(onValueChange).toHaveBeenCalledWith(true);
  });
});
