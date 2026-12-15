import { ORG_ID, syntheticBootstrap } from '@tests/utils/bootstrap';
import { createTestQueryClient, renderWithProviders } from '@tests/utils/renderWithProviders';
import { renderHook, screen } from '@testing-library/react-native';
import { onlineManager, QueryClientProvider } from '@tanstack/react-query';
import { Text } from 'react-native';

import type { Bootstrap } from '@/api';
import { AppText } from '@/components';
import { bootstrapKeys } from '@/hooks/useBootstrapQuery';
import { useAuthStore } from '@/stores/authStore';

import { CanAccess, PermissionGuard, usePermissions } from '..';

const permissions = { 'users.view': 'organization' };

function signedInWith(bootstrap?: Bootstrap) {
  useAuthStore.setState({ status: 'signedIn', organizationId: ORG_ID, accessToken: 'a' });
  const queryClient = createTestQueryClient();
  if (bootstrap) queryClient.setQueryData(bootstrapKeys.forOrganization(ORG_ID), bootstrap);
  return queryClient;
}

describe('CanAccess', () => {
  it('shows its children only with the permission, else the fallback', async () => {
    const queryClient = signedInWith(syntheticBootstrap({ permissions }));
    await renderWithProviders(
      <>
        <CanAccess permission="users.view">
          <AppText>Users</AppText>
        </CanAccess>
        <CanAccess permission="users.create" fallback={<Text>No create</Text>}>
          <AppText>Create</AppText>
        </CanAccess>
      </>,
      { queryClient },
    );

    expect(screen.getByText('Users')).toBeOnTheScreen();
    expect(screen.queryByText('Create')).toBeNull();
    expect(screen.getByText('No create')).toBeOnTheScreen();
  });
});

describe('PermissionGuard', () => {
  it('lets the screen through with the permission', async () => {
    const queryClient = signedInWith(syntheticBootstrap({ permissions }));
    await renderWithProviders(
      <PermissionGuard anyOf={['users.view', 'roles.view']}>
        <AppText>Screen</AppText>
      </PermissionGuard>,
      { queryClient },
    );

    expect(screen.getByText('Screen')).toBeOnTheScreen();
  });

  it('shows access denied without it', async () => {
    const queryClient = signedInWith(syntheticBootstrap({ permissions }));
    await renderWithProviders(
      <PermissionGuard permission="roles.view">
        <AppText>Screen</AppText>
      </PermissionGuard>,
      { queryClient },
    );

    expect(screen.queryByText('Screen')).toBeNull();
    expect(screen.getByRole('header')).toHaveTextContent('No access');
  });

  it('waits for the bootstrap instead of guessing', async () => {
    useAuthStore.setState({ status: 'signedOut' });
    await renderWithProviders(
      <PermissionGuard permission="users.view">
        <AppText>Screen</AppText>
      </PermissionGuard>,
    );

    expect(screen.queryByText('Screen')).toBeNull();
    expect(screen.getByLabelText('Loading')).toBeOnTheScreen();
  });

  it('says it is offline when the bootstrap waits for the network', async () => {
    const queryClient = signedInWith();
    onlineManager.setOnline(false);
    try {
      await renderWithProviders(
        <PermissionGuard permission="users.view">
          <AppText>Screen</AppText>
        </PermissionGuard>,
        { queryClient },
      );

      expect(screen.queryByText('Screen')).toBeNull();
      expect(screen.getByRole('header')).toHaveTextContent("You're offline");
    } finally {
      onlineManager.setOnline(true);
    }
  });
});

describe('usePermissions', () => {
  it('answers checks and scopes, and nothing for built-in names', async () => {
    const queryClient = signedInWith(syntheticBootstrap({ permissions }));
    const { result } = await renderHook(() => usePermissions(), {
      wrapper: ({ children }) => (
        <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
      ),
    });

    expect(result.current.ready).toBe(true);
    expect(result.current.can('users.view')).toBe(true);
    expect(result.current.scopeOf('users.view')).toBe('organization');
    expect(result.current.scopeOf('toString')).toBeNull();
  });
});
