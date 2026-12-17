import { fireEvent, screen } from '@testing-library/react-native';
import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { I18nManager, StyleSheet } from 'react-native';

import {
  AppSwitch,
  AppText,
  AppTextInput,
  FormSelect,
  FormSwitch,
  SearchBar,
  SelectField,
} from '@/components';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

const STATUSES = [
  { value: 'active', label: 'Active' },
  { value: 'suspended', label: 'Suspended', description: 'Cannot sign in' },
] as const;

describe('AppTextInput', () => {
  it('ends a long value in an ellipsis on iOS, and wraps it where there are more lines', async () => {
    await renderWithProviders(
      <>
        <AppTextInput accessibilityLabel="Email" value="somebody@ems-demo.example" />
        <AppTextInput accessibilityLabel="Notes" multiline />
      </>,
    );
    expect(screen.getByLabelText('Email').props.lineBreakModeIOS).toBe('tail');
    expect(screen.getByLabelText('Notes').props.lineBreakModeIOS).toBeUndefined();
  });
});

describe('SearchBar', () => {
  function Search() {
    const [text, setText] = useState('');
    return <SearchBar value={text} onChangeText={setText} placeholder="Search users" />;
  }

  it('is named by its placeholder, and clears what was typed', async () => {
    await renderWithProviders(<Search />);
    const field = screen.getByLabelText('Search users');
    expect(screen.queryByRole('button', { name: 'Clear search' })).toBeNull();

    await fireEvent.changeText(field, 'demo');
    expect(field.props.value).toBe('demo');
    await fireEvent.press(screen.getByRole('button', { name: 'Clear search' }));

    expect(screen.getByLabelText('Search users').props.value).toBe('');
    expect(screen.queryByRole('button', { name: 'Clear search' })).toBeNull();
  });
});

describe('AppTextInput', () => {
  const border = () => {
    const { borderColor, boxShadow } = StyleSheet.flatten(
      screen.getByLabelText('Name').props.style,
    );
    return { borderColor, halo: boxShadow };
  };

  it('shows a focus ring while focused, and still tells the caller', async () => {
    const onFocus = jest.fn();
    const onBlur = jest.fn();
    await renderWithProviders(
      <AppTextInput accessibilityLabel="Name" onFocus={onFocus} onBlur={onBlur} />,
    );
    const resting = border();

    await fireEvent(screen.getByLabelText('Name'), 'focus');
    expect(border().borderColor).not.toBe(resting.borderColor);
    expect(border().halo).toEqual(expect.stringContaining('4px'));
    expect(resting.halo).toBeUndefined();
    expect(onFocus).toHaveBeenCalledTimes(1);

    await fireEvent(screen.getByLabelText('Name'), 'blur');
    expect(border()).toEqual(resting);
    expect(onBlur).toHaveBeenCalledTimes(1);
  });

  it('keeps the error border while focused', async () => {
    await renderWithProviders(<AppTextInput accessibilityLabel="Name" invalid />);
    const invalid = border().borderColor;

    await fireEvent(screen.getByLabelText('Name'), 'focus');
    expect(border().borderColor).toBe(invalid);
  });

  it.each([
    ['ar', true, 'right'],
    ['en', false, 'left'],
  ] as const)(
    'starts its text under the label in %s, codes included',
    async (language, rtl, side) => {
      jest.replaceProperty(I18nManager, 'isRTL', rtl);
      await renderWithProviders(
        <>
          <AppTextInput accessibilityLabel="Name" />
          <AppTextInput accessibilityLabel="Code" ltr />
        </>,
        { language },
      );
      expect(screen.getByLabelText('Name')).toHaveStyle({ textAlign: side });
      expect(screen.getByLabelText('Code')).toHaveStyle({
        textAlign: side,
        writingDirection: 'ltr',
      });
      jest.restoreAllMocks();
    },
  );
});

describe('AppSwitch and FormSwitch', () => {
  it('reads its label and description once, on the switch', async () => {
    await renderWithProviders(
      <AppSwitch label="Email me" description="About approvals" value onValueChange={jest.fn()} />,
    );

    const toggle = screen.getByRole('switch', { name: 'Email me' });
    expect(toggle.props.accessibilityHint).toBe('About approvals');
    expect(screen.queryByText('Email me')).toBeNull();
    // Hidden on both platforms: iOS reads the first prop, Android the second.
    const text = screen.getByText('Email me', { includeHiddenElements: true }).parent!;
    expect(text.props.accessibilityElementsHidden).toBe(true);
    expect(text.props.importantForAccessibility).toBe('no-hide-descendants');
  });

  function Settings() {
    const { control, watch } = useForm({ defaultValues: { notify: false } });
    return (
      <>
        <FormSwitch control={control} name="notify" label="Email me" />
        <AppText>{watch('notify') ? 'on' : 'off'}</AppText>
      </>
    );
  }

  it('changes the form’s value', async () => {
    await renderWithProviders(<Settings />);
    expect(screen.getByText('off')).toBeOnTheScreen();

    expect(screen.getByRole('switch', { name: 'Email me' })).not.toBeChecked();
    await fireEvent(screen.getByRole('switch', { name: 'Email me' }), 'valueChange', true);
    expect(screen.getByText('on')).toBeOnTheScreen();
    expect(screen.getByRole('switch', { name: 'Email me' })).toBeChecked();
  });
});

describe('SelectField', () => {
  it('opens a sheet of options and takes the one chosen', async () => {
    const onChange = jest.fn();
    await renderWithProviders(
      <SelectField label="Status" value="active" options={STATUSES} onChange={onChange} />,
    );

    await fireEvent.press(screen.getByRole('button', { name: 'Status: Active' }));
    expect(screen.getByRole('header', { name: 'Status' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Active', selected: true })).toBeOnTheScreen();

    await fireEvent.press(screen.getByRole('button', { name: 'Suspended, Cannot sign in' }));
    expect(onChange).toHaveBeenCalledWith('suspended');
    expect(screen.queryByRole('header', { name: 'Status' })).toBeNull();
  });

  it('closes without choosing', async () => {
    const onChange = jest.fn();
    await renderWithProviders(
      <SelectField label="Status" value={null} options={STATUSES} onChange={onChange} />,
    );

    await fireEvent.press(screen.getByRole('button', { name: 'Status: Not chosen' }));
    await fireEvent.press(screen.getByRole('button', { name: 'Close' }));
    expect(screen.queryByRole('header', { name: 'Status' })).toBeNull();
    expect(onChange).not.toHaveBeenCalled();
  });

  it.each(['row', 'stackedRow'] as const)('shows its label and choice as a %s', async (variant) => {
    const onChange = jest.fn();
    await renderWithProviders(
      <SelectField
        variant={variant}
        icon="translate"
        label="Status"
        value="active"
        options={STATUSES}
        onChange={onChange}
      />,
    );

    expect(screen.getByText('Status')).toBeOnTheScreen();
    expect(screen.getByText('Active')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Status: Active' }));
    await fireEvent.press(screen.getByRole('button', { name: 'Suspended, Cannot sign in' }));
    expect(onChange).toHaveBeenCalledWith('suspended');
  });

  it('is a plain row while disabled', async () => {
    await renderWithProviders(
      <SelectField
        variant="row"
        label="Status"
        value="active"
        options={STATUSES}
        disabled
        onChange={jest.fn()}
      />,
    );
    expect(screen.queryByRole('button')).not.toBeOnTheScreen();
    expect(screen.getByText('Active')).toBeOnTheScreen();
  });

  it('does not open while disabled', async () => {
    await renderWithProviders(
      <SelectField label="Status" value={null} options={STATUSES} onChange={jest.fn()} disabled />,
    );

    await fireEvent.press(screen.getByRole('button', { name: 'Status: Not chosen' }));
    expect(screen.queryByRole('header', { name: 'Status' })).toBeNull();
  });
});

describe('FormSelect', () => {
  function StatusForm({ error }: { error?: string }) {
    const { control, setError, watch } = useForm<{ status: string | null }>({
      defaultValues: { status: null },
    });
    useEffect(() => {
      if (error) setError('status', { message: error });
    }, [error, setError]);
    return (
      <>
        <FormSelect
          control={control}
          name="status"
          label="Status"
          options={STATUSES}
          placeholder="Choose a status"
          required
        />
        <AppText>{`value=${watch('status') ?? 'none'}`}</AppText>
      </>
    );
  }

  it('says the field is required, and sets the form’s value', async () => {
    await renderWithProviders(<StatusForm />);

    await fireEvent.press(
      screen.getByRole('button', { name: 'Status, required: Choose a status' }),
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Active' }));
    expect(screen.getByText('value=active')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Status, required: Active' })).toBeOnTheScreen();
  });

  it('shows its error as an alert', async () => {
    await renderWithProviders(<StatusForm error="Choose a status." />);
    expect(await screen.findByRole('alert')).toHaveAccessibleName('Choose a status.');
  });
});
