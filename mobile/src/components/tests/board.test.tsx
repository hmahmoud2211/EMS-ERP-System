import { screen } from '@testing-library/react-native';

import { AppText, Board } from '@/components';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

const COLUMNS = [
  { key: 'new', title: 'New', count: '2', body: <AppText>Two cards</AppText> },
  {
    key: 'won',
    title: 'Won',
    count: '1',
    detail: 'EGP 5,000',
    tone: 'success' as const,
    body: <AppText>One card</AppText>,
  },
];

describe('Board', () => {
  it('reads out each column with how many it holds, and what they are worth', async () => {
    await renderWithProviders(<Board columns={COLUMNS} />);
    const headers = screen.getAllByRole('header');
    expect(headers.map((header) => header.props.accessibilityLabel as string)).toEqual([
      'New, 2',
      'Won, 1, EGP 5,000',
    ]);
    expect(screen.getByText('Two cards')).toBeOnTheScreen();
    expect(screen.getByText('One card')).toBeOnTheScreen();
  });
});
