import { DateTimePickerAndroid } from '@react-native-community/datetimepicker';
import { cleanup, fireEvent, screen } from '@testing-library/react-native';
import { useForm } from 'react-hook-form';
import { Platform } from 'react-native';

import { DateField, type DateFieldProps, FormDateField } from '@/components';
import { formatCalendarDate } from '@/localization';
import { fromCalendarDate, toCalendarDate } from '@/utils/calendarDate';
import { pickOnIos } from '@tests/utils/datePicker';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

afterEach(() => jest.restoreAllMocks());

describe('calendar dates', () => {
  it('turn into a day on the device and back, at noon so no time zone moves them', () => {
    const date = fromCalendarDate('2026-03-09');
    expect([date.getFullYear(), date.getMonth(), date.getDate(), date.getHours()]).toEqual([
      2026, 2, 9, 12,
    ]);
    expect(toCalendarDate(date)).toBe('2026-03-09');
    expect(toCalendarDate(fromCalendarDate(null))).toBe(toCalendarDate(new Date()));
  });

  it('show the same day in any time zone', () => {
    const context = { language: 'en', digits: 'latn', timeZone: 'Pacific/Honolulu' } as const;
    expect(formatCalendarDate('2026-03-09', context)).toBe('9 Mar 2026');
    expect(formatCalendarDate('2026-03-09', { ...context, timeZone: 'Pacific/Kiritimati' })).toBe(
      '9 Mar 2026',
    );
  });
});

describe('DateField', () => {
  it('opens a calendar in a sheet on iOS and gives back the picked day', async () => {
    const onChange = jest.fn();
    await renderWithProviders(<DateField label="Joined on" value={null} onChange={onChange} />);

    await fireEvent.press(screen.getByRole('button', { name: 'Joined on: Not chosen' }));
    expect(await screen.findByRole('header', { name: 'Joined on' })).toBeOnTheScreen();
    await pickOnIos(new Date(2026, 0, 15, 9));
    expect(onChange).toHaveBeenCalledWith('2026-01-15');
  });

  it('takes the day its calendar shows when Done is pressed, though none was tapped', async () => {
    const today = toCalendarDate(new Date());
    const onChange = jest.fn();
    const open = async (props: Partial<DateFieldProps> = {}) => {
      await cleanup();
      onChange.mockClear();
      await renderWithProviders(
        <DateField label="Joined on" value={null} onChange={onChange} {...props} />,
      );
      await fireEvent.press(screen.getByRole('button', { name: /^Joined on/ }));
    };
    const press = (name: string) => fireEvent.press(screen.getByRole('button', { name }));

    await open();
    await press('Done');
    expect(onChange.mock.calls).toEqual([[today]]);
    expect(screen.queryByTestId('date-field-picker')).not.toBeOnTheScreen();
    // Close leaves it empty, and there is nothing to clear yet.
    await open({ onClear: jest.fn() });
    expect(screen.queryByRole('button', { name: 'Clear' })).not.toBeOnTheScreen();
    await press('Close');
    expect(onChange).not.toHaveBeenCalled();
    // Today can't be picked: the nearest day that can, which is where the calendar stands.
    await open({ minimumDate: '2999-02-01' });
    await press('Done');
    expect(onChange.mock.calls).toEqual([['2999-02-01']]);
    await open({ maximumDate: '2001-02-01' });
    await press('Done');
    expect(onChange.mock.calls).toEqual([['2001-02-01']]);
    // A day chosen before stays as it is.
    await open({ value: '2026-02-01' });
    await press('Done');
    expect(onChange).not.toHaveBeenCalled();
  });

  it('clears a chosen day from the sheet, and closes it', async () => {
    const onClear = jest.fn();
    await renderWithProviders(
      <DateField label="Left on" value="2026-02-01" onChange={jest.fn()} onClear={onClear} />,
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Left on: 1 Feb 2026' }));
    await fireEvent.press(screen.getByRole('button', { name: 'Clear' }));
    expect(onClear).toHaveBeenCalledTimes(1);
    expect(screen.queryByTestId('date-field-picker')).not.toBeOnTheScreen();
  });

  it('uses the system dialog on Android, where a picked day may be cleared', async () => {
    jest.replaceProperty(Platform, 'OS', 'android');
    const open = jest.spyOn(DateTimePickerAndroid, 'open').mockImplementation(() => undefined);
    const onChange = jest.fn();
    const onClear = jest.fn();
    const props = { label: 'Left on', value: '2026-02-01', onChange };
    const view = await renderWithProviders(<DateField {...props} required />);
    const press = () => fireEvent.press(screen.getByRole('button', { name: /^Left on/ }));

    await press();
    const options = open.mock.calls[0]![0];
    expect(toCalendarDate(options.value)).toBe('2026-02-01');
    // A date that must be there has nothing to clear; a dismissed dialog changes nothing.
    expect(options.neutralButton).toBeUndefined();
    const event = { nativeEvent: { timestamp: 0, utcOffset: 0 } };
    options.onValueChange?.(event, new Date(2026, 1, 3, 12));
    expect(onChange).toHaveBeenCalledWith('2026-02-03');

    await view.unmount();
    await renderWithProviders(<DateField {...props} onClear={onClear} />);
    await press();
    const optional = open.mock.calls[1]![0];
    expect(optional.neutralButton).toEqual({ label: 'Clear' });
    optional.onNeutralButtonPress?.();
    expect(onClear).toHaveBeenCalled();
  });
});

describe('FormDateField', () => {
  function Form() {
    const { control } = useForm<{ joined_on: string | null }>({
      defaultValues: { joined_on: '2026-01-10' },
    });
    return <FormDateField control={control} name="joined_on" label="Joined on" required />;
  }

  it('shows the form’s day and takes a new one', async () => {
    await renderWithProviders(<Form />);
    await fireEvent.press(screen.getByRole('button', { name: 'Joined on, required: 10 Jan 2026' }));
    await pickOnIos(new Date(2026, 0, 12, 12));
    await fireEvent.press(screen.getByRole('button', { name: 'Done' }));

    expect(
      screen.getByRole('button', { name: 'Joined on, required: 12 Jan 2026' }),
    ).toBeOnTheScreen();
  });
});
