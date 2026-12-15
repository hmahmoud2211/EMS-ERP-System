import { screen } from '@testing-library/react-native';
import { I18nManager, StyleSheet } from 'react-native';

import { AppIcon, type AppIconName } from '@/components';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

// The theme follows the native layout direction, which Arabic turns on at the next start (D-008).
async function renderIcon(name: AppIconName, rtl: boolean) {
  jest.replaceProperty(I18nManager, 'isRTL', rtl);
  await renderWithProviders(<AppIcon name={name} accessibilityLabel="icon" />, {
    language: rtl ? 'ar' : 'en',
  });
  return StyleSheet.flatten(screen.getByLabelText('icon').props.style);
}

describe('AppIcon', () => {
  afterEach(() => jest.restoreAllMocks());

  it('mirrors a direction icon right to left', async () => {
    expect((await renderIcon('chevron-right', true)).transform).toEqual([{ scaleX: -1 }]);
  });

  it('leaves it as it is left to right', async () => {
    expect((await renderIcon('chevron-right', false)).transform).toBeUndefined();
  });

  it('never mirrors an icon without a direction', async () => {
    expect((await renderIcon('home-variant-outline', true)).transform).toBeUndefined();
  });

  it('is hidden from screen readers unless it stands alone with a label', async () => {
    await renderWithProviders(<AppIcon name="logout" />);

    expect(screen.queryByText(/./)).toBeNull();
    const glyph = screen.getByText(/./, { includeHiddenElements: true });
    expect(glyph.props.accessible).toBe(false);
  });
});
