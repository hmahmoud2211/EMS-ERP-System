import { screen } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';

import { LtrText } from '@/components';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

describe('LtrText', () => {
  it('isolates the value left to right inside Arabic text', async () => {
    await renderWithProviders(<LtrText testID="code">PO-2026-0042</LtrText>, { language: 'ar' });

    const text = screen.getByTestId('code');
    expect(text).toHaveTextContent('⁦PO-2026-0042⁩');
    expect(StyleSheet.flatten(text.props.style).writingDirection).toBe('ltr');
  });

  it('keeps the caller’s style and props', async () => {
    await renderWithProviders(
      <LtrText testID="email" numberOfLines={1} accessibilityLabel="email">
        user@ems-demo.example
      </LtrText>,
    );

    const text = screen.getByTestId('email');
    expect(text.props.numberOfLines).toBe(1);
    expect(screen.getByLabelText('email')).toBeOnTheScreen();
  });

  it('leaves the invisible marks out of what is there to copy', async () => {
    await renderWithProviders(
      <LtrText testID="key" selectable>
        JBSW-Y3DP
      </LtrText>,
      { language: 'ar' },
    );
    const text = screen.getByTestId('key');
    expect(text.props.children).toBe('JBSW-Y3DP');
    expect(StyleSheet.flatten(text.props.style).writingDirection).toBe('ltr');
  });
});
