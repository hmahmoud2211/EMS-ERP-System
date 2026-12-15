import { screen } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';

import { ListGroup, ListItem } from '@/components';
import { darkTokens } from '@/theme/tokens/dark';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

describe('ListGroup', () => {
  it('heads its rows and puts a separator between each, skipping empty slots', async () => {
    const hiddenRow = false as boolean;
    await renderWithProviders(
      <ListGroup title="Settings">
        <ListItem title="Preferences" onPress={jest.fn()} />
        {hiddenRow && <ListItem title="Hidden" />}
        <ListItem title="Security" onPress={jest.fn()} />
      </ListGroup>,
    );

    expect(screen.getByRole('header', { name: 'Settings' })).toBeOnTheScreen();
    const rows = screen.getAllByRole('button');
    expect(rows.map((row) => row.props.accessibilityLabel)).toEqual(['Preferences', 'Security']);
    // Two rows, one separator: the rows' surface holds three children.
    const clip = rows[0]!.parent!;
    expect(clip.children).toHaveLength(3);
    expect(screen.queryByText('Hidden')).not.toBeOnTheScreen();
  });

  it('draws nothing, heading included, without rows', async () => {
    await renderWithProviders(<ListGroup title="Administration">{[].map(() => null)}</ListGroup>);
    expect(screen.queryByRole('header', { name: 'Administration' })).not.toBeOnTheScreen();
  });

  it('sits on the elevated surface in dark mode', async () => {
    await renderWithProviders(
      <ListGroup>
        <ListItem title="About" onPress={jest.fn()} />
      </ListGroup>,
      { preference: 'dark' },
    );
    const surface = screen.getByRole('button', { name: 'About' }).parent!.parent!;
    expect(StyleSheet.flatten(surface.props.style).backgroundColor).toBe(
      darkTokens.colors.surfaceElevated,
    );
  });
});
