import { ORG_ID, syntheticBootstrap } from '@tests/utils/bootstrap';
import { createTestQueryClient, renderWithProviders } from '@tests/utils/renderWithProviders';
import { fireEvent, screen } from '@testing-library/react-native';
import { router } from 'expo-router';

import type { ModuleEntry } from '@/config/modules';
import { WorkScreen } from '@/features/work';
import { bootstrapKeys } from '@/hooks/useBootstrapQuery';
import { useAuthStore } from '@/stores/authStore';

jest.mock('expo-router', () => ({ router: { push: jest.fn() } }));

// Stand-ins for the registry, which has no Work module yet: their titles reuse existing text.
jest.mock('@/config/modules', () => {
  const actual = jest.requireActual<typeof import('@/config/modules')>('@/config/modules');
  const entry = (id: string, category: string, order: number, titleKey: string) => ({
    id,
    titleKey,
    icon: 'view-grid-outline',
    route: `/${id}`,
    entryPermissions: [`${id}.view`],
    category,
    order,
    placement: 'work',
  });
  const MODULES: ModuleEntry[] = [
    entry('insights_a', 'insights', 10, 'nav.tabs.more') as ModuleEntry,
    entry('people_b', 'people', 20, 'nav.tabs.work') as ModuleEntry,
    entry('people_a', 'people', 10, 'nav.tabs.home') as ModuleEntry,
    entry('hidden', 'people', 30, 'auth.login.title') as ModuleEntry,
  ];
  return { ...actual, MODULES };
});

async function renderWork(modules: string[], language: 'en' | 'ar' = 'en') {
  useAuthStore.setState({ status: 'signedIn', organizationId: ORG_ID });
  const queryClient = createTestQueryClient();
  const permissions = Object.fromEntries(modules.map((id) => [`${id}.view`, 'organization']));
  queryClient.setQueryData(
    bootstrapKeys.forOrganization(ORG_ID),
    syntheticBootstrap({ modules, permissions }),
  );
  await renderWithProviders(<WorkScreen />, { queryClient, language });
}

describe('WorkScreen', () => {
  it('groups the modules the user can open by category, in order', async () => {
    await renderWork(['people_a', 'people_b', 'insights_a']);

    const headers = screen.getAllByRole('header').map((header) => header.props.children);
    expect(headers).toEqual(['Work', 'People', 'Insights']);
    const tiles = screen.getAllByRole('button').map((tile) => tile.children);
    expect(tiles.flat(Infinity).length).toBeGreaterThan(0);
    expect(screen.queryByText('Sign in')).toBeNull();
  });

  it('opens a module’s route', async () => {
    await renderWork(['people_a']);
    await fireEvent.press(screen.getByRole('button', { name: /Home/ }));

    expect(router.push).toHaveBeenCalledWith('/people_a');
  });

  it('explains an empty Work tab, in Arabic too', async () => {
    await renderWork([], 'ar');

    expect(screen.getByText('لا يوجد شيء هنا بعد')).toBeOnTheScreen();
  });
});
