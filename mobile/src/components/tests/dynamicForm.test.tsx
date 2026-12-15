import { fireEvent, screen } from '@testing-library/react-native';
import { useEffect } from 'react';
import { useForm, useWatch } from 'react-hook-form';

import type { ListResponse, RecordSource } from '@/api';
import {
  DynamicForm,
  type DynamicFormDefinition,
  type DynamicFormValues,
  initialValues,
  parseFormDefinition,
  toRequestValues,
} from '@/components';
import { usePreferencesStore } from '@/stores/preferencesStore';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

afterEach(() => usePreferencesStore.setState({ language: 'en' }));

interface Item {
  id: string;
  name: string;
}

const source: RecordSource<Item> = {
  queryKey: (term) => ['synthetic', term],
  fetchPage: async (): Promise<ListResponse<Item>> => ({
    items: [{ id: 'e-1', name: 'Synthetic employee' }],
    page: { limit: 30, next_cursor: null, has_more: false },
  }),
  toOption: (item) => ({ id: item.id, label: item.name }),
};

const EXTRAS = [
  { value: 'hotel', label_en: 'Hotel' },
  { value: 'car', label_en: 'Car' },
];

const FORM = parseFormDefinition({
  sections: [
    {
      key: 'trip',
      title_en: 'Trip',
      title_ar: 'الرحلة',
      fields: [
        { key: 'destination', type: 'text', label_en: 'Destination', required: true },
        {
          key: 'trip',
          type: 'radio',
          label_en: 'Trip type',
          label_ar: 'نوع الرحلة',
          options: [
            { value: 'domestic', label_en: 'Domestic', label_ar: 'داخلية' },
            { value: 'abroad', label_en: 'Abroad', label_ar: 'خارجية' },
          ],
        },
        {
          key: 'passport',
          type: 'text',
          label_en: 'Passport',
          visible_when: { field: 'trip', op: 'eq', value: 'abroad' },
        },
        { key: 'secret', type: 'password', label_en: 'Never rendered' },
      ],
    },
    {
      key: 'costs',
      fields: [
        { key: 'budget', type: 'currency', label_en: 'Budget', currencies: ['EGP'] },
        { key: 'extras', type: 'multi_select', label_en: 'Extras', options: EXTRAS },
        { key: 'agree', type: 'checkbox', label_en: 'I agree', required: true },
        { key: 'backup', type: 'employee', label_en: 'Backup' },
      ],
    },
  ],
}) as DynamicFormDefinition;

function Host({ onValues }: { onValues: (values: Record<string, unknown>) => void }) {
  const { control } = useForm<DynamicFormValues>({
    defaultValues: { values: initialValues(FORM) },
  });
  const values = useWatch({ control, name: 'values' });
  useEffect(() => onValues(toRequestValues(FORM, values)), [onValues, values]);
  return (
    <DynamicForm
      definition={FORM}
      control={control}
      sources={{ employee: source, department: source, filePurpose: 'approvals.attachment' }}
    />
  );
}

const latest = (onValues: jest.Mock) => onValues.mock.calls.at(-1)?.[0] as Record<string, unknown>;

describe('DynamicForm', () => {
  it('renders the allowlisted fields of each section, and leaves out unknown types', async () => {
    await renderWithProviders(<Host onValues={jest.fn()} />);
    expect(screen.getByText('Trip')).toBeTruthy();
    expect(screen.getByLabelText('Destination, required')).toBeTruthy();
    expect(screen.getByRole('radio', { name: 'Domestic' })).toBeTruthy();
    expect(screen.getByRole('checkbox', { name: 'I agree, required' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Backup: Not chosen' })).toBeTruthy();
    expect(screen.getByText('EGP')).toBeTruthy();
    expect(screen.queryByText('Never rendered')).toBeNull();
  });

  it('shows a field once its condition holds, and never sends it while hidden', async () => {
    const onValues = jest.fn();
    await renderWithProviders(<Host onValues={onValues} />);
    expect(screen.queryByLabelText('Passport')).toBeNull();

    await fireEvent.press(screen.getByRole('radio', { name: 'Abroad' }));
    await fireEvent.changeText(screen.getByLabelText('Passport'), 'A1234567');
    expect(latest(onValues)).toMatchObject({ trip: 'abroad', passport: 'A1234567' });

    await fireEvent.press(screen.getByRole('radio', { name: 'Domestic' }));
    expect(screen.queryByLabelText('Passport')).toBeNull();
    expect(latest(onValues)).not.toHaveProperty('passport');
  });

  it('takes an amount, several choices, and a ticked box', async () => {
    const onValues = jest.fn();
    await renderWithProviders(<Host onValues={onValues} />);
    await fireEvent.changeText(screen.getByLabelText('Budget: amount'), '1500.50');
    await fireEvent.press(screen.getByRole('button', { name: 'Extras: Not chosen' }));
    await fireEvent.press(screen.getByText('Car'));
    await fireEvent.press(screen.getByText('Hotel'));
    await fireEvent.press(screen.getByRole('button', { name: 'Done' }));
    await fireEvent.press(screen.getByRole('checkbox', { name: 'I agree, required' }));

    expect(screen.getByRole('button', { name: 'Extras: Hotel, Car' })).toBeTruthy();
    expect(latest(onValues)).toMatchObject({
      budget: { amount: '1500.50', currency: 'EGP' },
      extras: ['hotel', 'car'],
      agree: true,
    });
  });

  it('uses the Arabic labels in Arabic', async () => {
    usePreferencesStore.setState({ language: 'ar' });
    await renderWithProviders(<Host onValues={jest.fn()} />, { language: 'ar' });
    expect(screen.getByText('الرحلة')).toBeTruthy();
    expect(screen.getByRole('radio', { name: 'خارجية' })).toBeTruthy();
    // A field with only an English label keeps it.
    expect(screen.getByLabelText(/^Destination/)).toBeTruthy();
  });
});
