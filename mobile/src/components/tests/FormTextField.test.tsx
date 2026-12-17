import { fireEvent, screen } from '@testing-library/react-native';
import { useEffect } from 'react';
import { useForm } from 'react-hook-form';

import { FormTextField } from '@/components';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

function Sample({ error }: { error?: string }) {
  const { control, setError } = useForm({ defaultValues: { email: '' } });
  useEffect(() => {
    if (error) setError('email', { message: error });
  }, [error, setError]);
  return (
    <FormTextField control={control} name="email" label="Email" required helper="Work email" />
  );
}

describe('FormTextField', () => {
  it('reads out the label and that the field is required, once', async () => {
    await renderWithProviders(<Sample />);

    expect(screen.getByLabelText('Email, required')).toBeOnTheScreen();
    // The visible label is hidden from screen readers: the input already says it.
    expect(screen.queryByText('Email *')).toBeNull();
    const label = screen.getByText('Email *', { includeHiddenElements: true });
    // Hidden on both platforms: iOS reads the first prop, Android the second.
    expect(label.props.accessibilityElementsHidden).toBe(true);
    expect(label.props.importantForAccessibility).toBe('no-hide-descendants');
    expect(screen.getByText('Work email')).toBeOnTheScreen();
  });

  it('says “required” in Arabic', async () => {
    await renderWithProviders(<Sample />, { language: 'ar' });

    expect(screen.getByLabelText('Email، مطلوب')).toBeOnTheScreen();
  });

  it('takes what is typed', async () => {
    await renderWithProviders(<Sample />);
    await fireEvent.changeText(screen.getByLabelText('Email, required'), 'a@ems-demo.example');

    expect(screen.getByLabelText('Email, required').props.value).toBe('a@ems-demo.example');
  });

  it('shows the error as an alert in place of the helper', async () => {
    await renderWithProviders(<Sample error="Enter an email." />);

    // Read out as the message alone, without the icon's glyph.
    expect(await screen.findByRole('alert')).toHaveAccessibleName('Enter an email.');
    expect(screen.queryByText('Work email')).toBeNull();
  });

  it('keeps a password dotted out until asked to show it', async () => {
    function Password() {
      const { control } = useForm({ defaultValues: { password: '' } });
      return <FormTextField control={control} name="password" label="Password" secureTextEntry />;
    }
    await renderWithProviders(<Password />);
    await fireEvent.changeText(screen.getByLabelText('Password'), 'synthetic-secret');
    expect(screen.getByLabelText('Password').props.secureTextEntry).toBe(true);

    await fireEvent.press(screen.getByRole('button', { name: 'Show what you typed: Password' }));
    expect(screen.getByLabelText('Password').props.secureTextEntry).toBe(false);
    expect(screen.getByLabelText('Password').props.value).toBe('synthetic-secret');

    await fireEvent.press(screen.getByRole('button', { name: 'Hide what you typed: Password' }));
    expect(screen.getByLabelText('Password').props.secureTextEntry).toBe(true);
  });
});
