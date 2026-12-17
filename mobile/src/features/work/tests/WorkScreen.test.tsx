import { ORG_ID, syntheticBootstrap } from '@tests/utils/bootstrap';
import { createTestQueryClient, renderWithProviders } from '@tests/utils/renderWithProviders';
import { fireEvent, screen } from '@testing-library/react-native';
import { router } from 'expo-router';

import type { ModuleEntry } from '@/config/modules';
import { WorkScreen } from '@/features/work';
import { bootstrapKeys } from '@/hooks/useBootstrapQuery';
import { useAuthStore } from '@/stores/authStore';

jest.mock('expo-router', () => ({ router: { push: jest.fn() } }));

// Stand-ins for the registry: their titles reuse existing text.
jest.mock('@/config/modules', () => {
  const actual = jest.requireActual<typeof import('@/config/modules')>('@/config/modules');
  const entry = (id: string, category: string, titleKey: string, placement = 'work') => ({
    id,
    titleKey,
    aboutKey: `modules.${id}.about`,
    icon: 'view-grid-outline',
    route: `/${id}`,
    entryPermissions: [`${id}.view`],
    category,
    order: 10,
    placement,
  });
  const MODULES = [
    entry('settings', 'administration', 'modules.settings.title', 'admin'),
    entry('documents', 'workspace', 'modules.documents.title', 'more'),
    entry('finance', 'finance', 'modules.finance.title'),
    entry('leave', 'people', 'modules.leave.title'),
    entry('calendar', 'workspace', 'modules.calendar.title', 'more'),
    entry('users', 'administration', 'modules.users.title', 'admin'),
  ] as unknown as ModuleEntry[];
  return { ...actual, MODULES };
});

const ALL = ['settings', 'documents', 'finance', 'leave', 'calendar', 'users'];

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

const headings = () => screen.getAllByRole('header').map((header) => header.props.children);

describe('Modules', () => {
  it('groups every module the user can open by category, administration last', async () => {
    await renderWork(ALL);

    expect(headings()).toEqual([
      'People',
      'Finance',
      'Workspace',
      'Administration',
      // The glass over the content is drawn after it.
      'Modules',
    ]);
    const users = screen.getByRole('button', { name: 'Users' });
    expect(users).toHaveProp('accessibilityHint', 'Accounts, and who can sign in');
  });

  it('leaves out what the user can’t open, and the search while there are few', async () => {
    await renderWork(['leave']);

    expect(headings()).toEqual(['People', 'Modules']);
    expect(screen.queryByLabelText('Search modules')).toBeNull();
    expect(screen.queryByRole('button', { name: 'Users' })).toBeNull();
  });

  it('finds a module by its name or by what is in it', async () => {
    await renderWork(ALL);
    await fireEvent.changeText(screen.getByLabelText('Search modules'), 'ledger');
    expect(headings()).toEqual(['Finance', 'Modules']);

    await fireEvent.changeText(screen.getByLabelText('Search modules'), 'nothing like it');
    expect(screen.getByRole('header', { name: 'No results' })).toBeOnTheScreen();
    await fireEvent.press(screen.getAllByRole('button', { name: 'Clear search' }).at(-1)!);
    expect(screen.getByRole('button', { name: 'Leave' })).toBeOnTheScreen();
  });

  it('opens a module’s route', async () => {
    await renderWork(['leave']);
    await fireEvent.press(screen.getByRole('button', { name: 'Leave' }));

    expect(router.push).toHaveBeenCalledWith('/leave');
  });

  it('explains an empty screen, in Arabic too', async () => {
    await renderWork([], 'ar');

    expect(screen.getByText('لا يوجد شيء هنا بعد')).toBeOnTheScreen();
  });
});
