import { render, screen } from '@testing-library/react-native';

import { StartupScreen } from '@/features/startup';

jest.mock('expo-constants', () => ({
  __esModule: true,
  default: { expoConfig: { name: 'Synthetic App' } },
}));

describe('StartupScreen', () => {
  it('shows the app name from the app config while it gets ready', async () => {
    await render(<StartupScreen />);

    expect(screen.getByRole('header')).toHaveTextContent('Synthetic App');
    expect(screen.getByLabelText('Synthetic App')).toBeOnTheScreen();
  });
});
