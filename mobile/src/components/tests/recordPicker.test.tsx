import { act, fireEvent, screen } from '@testing-library/react-native';
import { useForm } from 'react-hook-form';
import { Text } from 'react-native';

import type { ListResponse, PageRequest, RecordOption, RecordSource } from '@/api';
import { FormRecordPicker, FormRecordsPicker, RecordPicker } from '@/components';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

interface Department {
  id: string;
  name: string;
  code: string;
}

const DEPARTMENTS: Department[] = [
  { id: 'd-1', name: 'Sales (synthetic)', code: 'SAL' },
  { id: 'd-2', name: 'Support (synthetic)', code: 'SUP' },
];

/** Departments whose name contains the term, as the API would search them. */
function sourceOf(fetched: string[] = []): RecordSource<Department> {
  return {
    queryKey: (term) => ['departments', term],
    fetchPage: async (term: string, _request: PageRequest): Promise<ListResponse<Department>> => {
      fetched.push(term);
      const items = DEPARTMENTS.filter((item) => item.name.toLowerCase().includes(term));
      return { items, page: { limit: 30, next_cursor: null, has_more: false } };
    },
    toOption: (item) => ({ id: item.id, label: item.name, description: item.code }),
  };
}

describe('RecordPicker', () => {
  beforeEach(() => jest.useFakeTimers());
  afterEach(() => jest.useRealTimers());

  it('loads only once opened, searches, and gives back the choice', async () => {
    const fetched: string[] = [];
    const onChange = jest.fn();
    await renderWithProviders(
      <RecordPicker
        label="Department"
        value={null}
        source={sourceOf(fetched)}
        onChange={onChange}
      />,
    );
    expect(fetched).toEqual([]);
    await fireEvent.press(screen.getByRole('button', { name: 'Department: Not chosen' }));

    expect(await screen.findByText('Support (synthetic)')).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Search'), ' sal ');
    await act(async () => jest.advanceTimersByTime(300));
    const sales = await screen.findByRole('button', { name: /Sales/ });
    expect(screen.queryByText('Support (synthetic)')).not.toBeOnTheScreen();
    expect(fetched).toEqual(['', 'sal']);

    await fireEvent.press(sales);
    expect(onChange).toHaveBeenCalledWith({
      id: 'd-1',
      label: 'Sales (synthetic)',
      description: 'SAL',
    });
  });

  it('shows the known name of the chosen record, and marks it in the list', async () => {
    await renderWithProviders(
      <RecordPicker
        label="Department"
        value="d-2"
        valueLabel="Support (synthetic)"
        source={sourceOf()}
        onChange={jest.fn()}
        required
      />,
    );
    await fireEvent.press(
      screen.getByRole('button', { name: 'Department, required: Support (synthetic)' }),
    );

    expect(
      await screen.findByRole('button', { name: /Support/, selected: true }),
    ).toBeOnTheScreen();
    expect(screen.queryByText('None')).not.toBeOnTheScreen();
  });

  it('offers None for an optional choice, which clears it', async () => {
    const onChange = jest.fn();
    await renderWithProviders(
      <RecordPicker label="Parent" value="d-1" source={sourceOf()} onChange={onChange} clearable />,
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Parent: Chosen' }));
    await fireEvent.press(await screen.findByRole('button', { name: 'None' }));

    expect(onChange).toHaveBeenCalledWith(null);
  });
});

describe('FormRecordPicker', () => {
  beforeEach(() => jest.useFakeTimers());
  afterEach(() => jest.useRealTimers());

  function Form() {
    const { control, watch } = useForm<{ department_id: string | null }>({
      defaultValues: { department_id: null },
    });
    return (
      <>
        <FormRecordPicker
          control={control}
          name="department_id"
          label="Department"
          source={sourceOf()}
          required
        />
        <Text testID="value">{watch('department_id') ?? 'none'}</Text>
      </>
    );
  }

  it('keeps the chosen record’s id in the form, and shows its name', async () => {
    await renderWithProviders(<Form />);
    await fireEvent.press(screen.getByRole('button', { name: 'Department, required: Not chosen' }));
    await fireEvent.press(await screen.findByRole('button', { name: /Sales/ }));

    expect(screen.getByTestId('value')).toHaveTextContent('d-1');
    expect(
      screen.getByRole('button', { name: 'Department, required: Sales (synthetic)' }),
    ).toBeOnTheScreen();
  });
});

describe('FormRecordsPicker', () => {
  beforeEach(() => jest.useFakeTimers());
  afterEach(() => jest.useRealTimers());

  function Form({ chosen }: { chosen: RecordOption[] }) {
    const { control, watch } = useForm({ defaultValues: { departments: chosen } });
    return (
      <>
        <FormRecordsPicker
          control={control}
          name="departments"
          label="Departments"
          source={sourceOf()}
        />
        <Text testID="value">
          {watch('departments')
            .map((option) => option.id)
            .join()}
        </Text>
      </>
    );
  }

  it('ticks several, keeps the sheet open, and takes one out again', async () => {
    await renderWithProviders(<Form chosen={[]} />);
    await fireEvent.press(screen.getByRole('button', { name: 'Departments: Not chosen' }));
    await fireEvent.press(await screen.findByRole('button', { name: /^Sales/ }));
    await fireEvent.press(screen.getByRole('button', { name: /^Support/ }));
    expect(screen.getByTestId('value')).toHaveTextContent('d-1,d-2');
    await fireEvent.press(screen.getByRole('button', { name: /^Sales/, selected: true }));
    await fireEvent.press(screen.getByRole('button', { name: 'Done' }));
    expect(screen.getByTestId('value')).toHaveTextContent('d-2');
    expect(
      screen.getByRole('button', { name: 'Departments: Support (synthetic)' }),
    ).toBeOnTheScreen();
  });

  it('shows what is chosen first, once, even when the list doesn’t reach it', async () => {
    const gone = { id: 'd-9', label: 'Archive (synthetic)' };
    const sales = { id: 'd-1', label: 'Sales (synthetic)', description: 'SAL' };
    await renderWithProviders(<Form chosen={[gone, sales]} />);
    await fireEvent.press(screen.getByRole('button', { name: /^Departments/ }));
    await screen.findByRole('button', { name: /^Support/ });
    const rows = screen.getAllByRole('button', { name: /\(synthetic\)(, \w+)?$/ });
    // The field itself, then the sheet's rows.
    expect(rows.slice(1).map((row) => row.props.accessibilityLabel)).toEqual([
      'Archive (synthetic)',
      'Sales (synthetic), SAL',
      'Support (synthetic), SUP',
    ]);
    await fireEvent.press(screen.getByRole('button', { name: 'Archive (synthetic)' }));
    expect(screen.getByTestId('value')).toHaveTextContent('d-1');
    // Still there, unticked, to undo a slip.
    expect(screen.getByRole('button', { name: 'Archive (synthetic)' })).not.toBeSelected();
  });
});
