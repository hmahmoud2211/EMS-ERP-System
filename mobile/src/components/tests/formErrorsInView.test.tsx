import { zodResolver } from '@hookform/resolvers/zod';
import { cleanup, fireEvent, screen, waitFor } from '@testing-library/react-native';
import { type ReactElement, useState } from 'react';
import { type Control, useForm } from 'react-hook-form';
import { z } from 'zod';

import {
  AppButton,
  FormCheckbox,
  FormCurrencyField,
  FormDateField,
  FormDateRangeField,
  FormFileUpload,
  FormMultiSelect,
  FormRadioGroup,
  FormRecordPicker,
  FormRecordsPicker,
  FormSelect,
  FormSwitch,
  FormTextField,
  ScreenContainer,
  ToastProvider,
} from '@/components';
import { FormProblem } from '@/components/FormProblem';
import { keyboardFocus, layOut, noLayout } from '@tests/utils/layout';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

interface Values {
  fine: string;
  wrong: unknown;
}
const MESSAGE = 'Look at this one.';
const schema = z.object({ fine: z.string(), wrong: z.unknown().refine(() => false, MESSAGE) });

const OPTIONS = [{ value: 'one', label: 'One' }];
const NO_RECORDS = {
  queryKey: () => ['none'],
  fetchPage: () => Promise.reject(new Error('Only an open picker loads its records.')),
  toOption: () => ({ id: 'none', label: 'None' }),
};
const wrong = (control: Control<Values>) => ({ control, name: 'wrong' as const, label: 'Wrong' });

/** A form with a right field first, then `field`, which is wrong whatever it holds. */
function Form({ field }: { field: (control: Control<Values>) => ReactElement }) {
  const form = useForm<Values>({
    defaultValues: { fine: 'Fine', wrong: null },
    resolver: zodResolver(schema) as never,
  });
  return (
    <ScreenContainer scroll>
      <FormTextField control={form.control} name="fine" label="Fine" />
      {field(form.control)}
      <AppButton label="Save" onPress={() => void form.handleSubmit(jest.fn())()} />
    </ScreenContainer>
  );
}
async function save(
  field: (control: Control<Values>) => ReactElement,
  place: Parameters<typeof layOut>[0],
) {
  const scrollTo = layOut(place);
  await renderWithProviders(
    <ToastProvider>
      <Form field={field} />
    </ToastProvider>,
  );
  // A new screen starts at its top.
  scrollTo.mockClear();
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  expect(await screen.findByText(MESSAGE)).toBeOnTheScreen();
  return scrollTo;
}
const select = (control: Control<Values>) => <FormSelect {...wrong(control)} options={OPTIONS} />;

afterEach(noLayout);

describe('a field found wrong', () => {
  it.each<[string, (control: Control<Values>) => ReactElement]>([
    ['FormTextField', (control) => <FormTextField {...wrong(control)} />],
    [
      'FormCurrencyField',
      (control) => <FormCurrencyField {...wrong(control)} currencies={['EGP']} />,
    ],
    ['FormSelect', (control) => <FormSelect {...wrong(control)} options={OPTIONS} />],
    ['FormMultiSelect', (control) => <FormMultiSelect {...wrong(control)} options={OPTIONS} />],
    ['FormRadioGroup', (control) => <FormRadioGroup {...wrong(control)} options={OPTIONS} />],
    ['FormRecordPicker', (control) => <FormRecordPicker {...wrong(control)} source={NO_RECORDS} />],
    [
      'FormRecordsPicker',
      (control) => <FormRecordsPicker {...wrong(control)} source={NO_RECORDS} />,
    ],
    ['FormDateField', (control) => <FormDateField {...wrong(control)} />],
    ['FormDateRangeField', (control) => <FormDateRangeField {...wrong(control)} />],
    [
      'FormFileUpload',
      (control) => <FormFileUpload {...wrong(control)} purpose="documents.version" />,
    ],
    ['FormCheckbox', (control) => <FormCheckbox {...wrong(control)} />],
    ['FormSwitch', (control) => <FormSwitch {...wrong(control)} />],
  ])('comes into view, as a %s', async (_control, field) => {
    const scrollTo = await save(field, { top: 900, inContent: 1100 });
    await waitFor(() => expect(scrollTo).toHaveBeenCalled());
    // A gutter above it.
    expect(scrollTo).toHaveBeenLastCalledWith({ y: 1084, animated: false });
  });

  it('takes the keyboard too, where it is typed into', async () => {
    for (const field of [
      (control: Control<Values>) => <FormTextField {...wrong(control)} />,
      (control: Control<Values>) => <FormCurrencyField {...wrong(control)} currencies={['EGP']} />,
    ]) {
      const focus = keyboardFocus();
      await save(field, { top: 900 });
      expect(focus).toHaveBeenCalled();
      await cleanup();
    }
  });

  it.each([
    ['above', { top: 60 }, true],
    ['cut off at the bottom', { top: 660 }, true],
    ['whole', { top: 636 }, false],
    ['not shown at all, as on another step', { top: 0, height: 0 }, false],
  ])('%s: scrolls only when there is something to see there', async (_where, place, scrolls) => {
    const scrollTo = await save(select, place);
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    if (scrolls) await waitFor(() => expect(scrollTo).toHaveBeenCalled());
    else expect(scrollTo).not.toHaveBeenCalled();
  });

  it('goes to the very top for the first field, not past it', async () => {
    const scrollTo = await save(select, { top: -400, inContent: 8 });
    await waitFor(() => expect(scrollTo).toHaveBeenLastCalledWith({ y: 0, animated: false }));
  });
});

describe('why a form was not saved', () => {
  function Sending() {
    const [problem, setProblem] = useState<string | null>(null);
    return (
      <ScreenContainer scroll>
        <FormProblem message={problem} />
        <AppButton label="Save" onPress={() => setProblem('Another employee has this code.')} />
      </ScreenContainer>
    );
  }

  it('comes into view when it appears', async () => {
    const scrollTo = layOut({ top: 900 });
    await renderWithProviders(<Sending />);
    scrollTo.mockClear();
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(screen.getByText('Another employee has this code.')).toBeOnTheScreen();
    expect(scrollTo.mock.calls).toEqual([[{ y: 884, animated: false }]]);
  });
});
