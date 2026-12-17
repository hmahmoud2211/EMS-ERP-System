import { QueryClientProvider } from '@tanstack/react-query';
import { Stack } from 'expo-router';
import { fireEvent, renderRouter, screen } from 'expo-router/testing-library';
import type { ReactElement } from 'react';

import type { DataListQuery } from '@/api';
import { AppText, FormScreen, HubScreen, ListScreen, StepsScreen } from '@/components';
import { I18nProvider } from '@/localization';
import { ThemeProvider } from '@/theme';
import { createTestQueryClient } from '@tests/utils/renderWithProviders';

const DENIED = 'No access';

/** The shells set their title in the stack's header, so they render inside a stack. */
function renderInStack(ui: ReactElement) {
  const queryClient = createTestQueryClient();
  return renderRouter(
    {
      _layout: () => (
        <I18nProvider language="en">
          <ThemeProvider preference="light">
            <QueryClientProvider client={queryClient}>
              <Stack />
            </QueryClientProvider>
          </ThemeProvider>
        </I18nProvider>
      ),
      index: () => ui,
    },
    { initialUrl: '/' },
  );
}

describe('FormScreen', () => {
  const base = {
    title: 'Edit record',
    allowed: true,
    onSave: jest.fn(),
    saving: false,
    unsaved: false,
  };
  const field = <AppText>Field</AppText>;

  it('shows access denied without the grant, and nothing of the form', async () => {
    await renderInStack(
      <FormScreen {...base} allowed={false}>
        {field}
      </FormScreen>,
    );
    expect(await screen.findByText(DENIED)).toBeOnTheScreen();
    expect(screen.queryByText('Field')).not.toBeOnTheScreen();
  });

  it('waits for the record before showing the fields', async () => {
    const loading = {
      isPending: true,
      fetchStatus: 'fetching' as const,
      error: null,
      refetch: jest.fn(),
    };
    await renderInStack(
      <FormScreen {...base} loading={loading}>
        {field}
      </FormScreen>,
    );
    expect(await screen.findByLabelText('Loading')).toBeOnTheScreen();
    expect(screen.queryByText('Field')).not.toBeOnTheScreen();
  });

  it('shows the fields, Save, the error, and the actions', async () => {
    const deactivate = jest.fn();
    await renderInStack(
      <FormScreen
        {...base}
        formError="The record changed."
        actions={[
          { key: 'off', label: 'Deactivate', icon: 'pause-circle-outline', onPress: deactivate },
        ]}
      >
        {field}
      </FormScreen>,
    );
    expect(await screen.findByText('Field')).toBeOnTheScreen();
    expect(screen.getByText('The record changed.')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(base.onSave).toHaveBeenCalled();
    await fireEvent.press(screen.getByRole('button', { name: 'Deactivate' }));
    expect(deactivate).toHaveBeenCalled();
  });

  it('read-only, shows the fields without Save', async () => {
    await renderInStack(
      <FormScreen {...base} readOnly>
        {field}
      </FormScreen>,
    );
    expect(await screen.findByText('Field')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Save' })).not.toBeOnTheScreen();
  });
});

describe('ListScreen', () => {
  const query: DataListQuery<string> = {
    items: ['Cairo (synthetic)'],
    isPending: false,
    fetchStatus: 'idle',
    isError: false,
    error: null,
    isRefetching: false,
    refetch: jest.fn(),
    hasNextPage: false,
    isFetchingNextPage: false,
    isFetchNextPageError: false,
    fetchNextPage: jest.fn(),
  };
  const list = {
    title: 'Branches',
    query,
    renderItem: (item: string) => <AppText>{item}</AppText>,
    keyExtractor: (item: string) => item,
  };

  it('shows the list, with New for a user who may add', async () => {
    const create = jest.fn();
    await renderInStack(
      <ListScreen {...list} allowed create={{ label: 'New branch', onPress: create }} />,
    );
    expect(await screen.findByText('Cairo (synthetic)')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'New branch' }));
    expect(create).toHaveBeenCalled();
  });

  it('offers no New without the grant to add', async () => {
    await renderInStack(<ListScreen {...list} allowed create={null} />);
    expect(await screen.findByText('Cairo (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'New branch' })).not.toBeOnTheScreen();
  });

  it('shows access denied without the grant, and not the list', async () => {
    await renderInStack(<ListScreen {...list} allowed={false} />);
    expect(await screen.findByText(DENIED)).toBeOnTheScreen();
    expect(screen.queryByText('Cairo (synthetic)')).not.toBeOnTheScreen();
  });
});

describe('HubScreen', () => {
  it('lists the sections, each opening its own', async () => {
    const open = jest.fn();
    await renderInStack(
      <HubScreen
        title="Audit"
        intro="What happened."
        allowed
        sections={[{ key: 'log', title: 'Audit log', icon: 'history', onPress: open }]}
      />,
    );
    expect(await screen.findByText('What happened.')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Audit log' }));
    expect(open).toHaveBeenCalled();
  });

  it('shows access denied when no section is open to the user', async () => {
    await renderInStack(
      <HubScreen title="Audit" intro="What happened." allowed={false} sections={[]} />,
    );
    expect(await screen.findByText(DENIED)).toBeOnTheScreen();
    expect(screen.queryByText('What happened.')).not.toBeOnTheScreen();
  });
});

describe('StepsScreen', () => {
  const steps = [
    { key: 'who', title: 'Who', content: <AppText>Name</AppText> },
    { key: 'where', title: 'Where', content: <AppText>Branch</AppText> },
  ];
  const base = {
    title: 'New record',
    allowed: true,
    steps,
    onBack: jest.fn(),
    onNext: jest.fn(),
    finishLabel: 'Create',
    sending: false,
  };

  it('starts with the first step, with Next and no way back', async () => {
    await renderInStack(<StepsScreen {...base} current={0} />);
    expect(await screen.findByText('Name')).toBeOnTheScreen();
    expect(screen.getByRole('progressbar', { name: 'Step 1 of 2: Who' })).toHaveAccessibilityValue({
      min: 1,
      max: 2,
      now: 1,
    });
    await fireEvent.press(screen.getByRole('button', { name: 'Next' }));
    expect(base.onNext).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole('button', { name: 'Back' })).not.toBeOnTheScreen();
  });

  it('keeps the other steps, out of sight, and ends with what it does', async () => {
    await renderInStack(<StepsScreen {...base} current={1} formError="The code is taken." />);
    expect(await screen.findByText('Branch')).toBeOnTheScreen();
    expect(screen.queryByText('Name')).not.toBeOnTheScreen();
    expect(screen.getByText('Name', { includeHiddenElements: true })).toBeTruthy();
    expect(screen.getByText('The code is taken.')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Back' }));
    expect(base.onBack).toHaveBeenCalledTimes(1);
    expect(screen.getByRole('button', { name: 'Create' })).toBeOnTheScreen();
  });

  it('can’t go back while it sends, and shows nothing without the grant', async () => {
    const view = await renderInStack(<StepsScreen {...base} current={1} sending />);
    expect(await screen.findByRole('button', { name: 'Back' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Create' })).toBeDisabled();
    await view.unmount();

    await renderInStack(<StepsScreen {...base} current={0} allowed={false} />);
    expect(await screen.findByText(DENIED)).toBeOnTheScreen();
    expect(screen.queryByText('Name')).not.toBeOnTheScreen();
  });
});
