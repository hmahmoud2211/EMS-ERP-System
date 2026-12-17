import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { syntheticBranch } from './structureFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const MANAGER = adminBootstrap({
  'organizations.view': 'organization',
  'organizations.branches.manage': 'organization',
});
const ALEX = syntheticBranch('alex');
const LIST = '/admin/branches';
const BRANCH = '/admin/branches/alex';
const ASKED = 'Leave without saving?';

/** The branch's form, opened from the list, with a city typed into it. */
async function editBranch(answers: Parameters<typeof apiRoutes>[0] = {}) {
  answerApi(
    apiRoutes(
      {
        'get /branches': page([ALEX]),
        'get /branches/alex': { status: 200, data: ALEX },
        'patch /branches/alex': { status: 200, data: { ...ALEX, version: 2 } },
        'delete /branches/alex': { status: 204, data: null },
        ...answers,
      },
      { '/me/bootstrap': MANAGER },
    ),
  );
  const router = await startApp(LIST);
  await fireEvent.press(await screen.findByRole('button', { name: /^Alex/ }));
  await waitFor(() => expect(router.getPathname()).toBe(BRANCH));
  await fireEvent.changeText(await screen.findByLabelText('City'), 'Alexandria');
  return router;
}
const goBack = () => fireEvent.press(screen.getByRole('button', { name: 'Go back' }));

// What a form does with entries that weren't sent (`FormScreen`, `useDiscardGuard`), on one of them.
describe('leaving a form', () => {
  beforeEach(async () => {
    await resetApp();
    await saveSession(SAVED_SESSION);
  });
  afterEach(settleApp);
  afterEach(() => jest.restoreAllMocks());

  it('asks first once something was entered, and stays unless told to leave', async () => {
    const router = await editBranch();
    const staying = confirmWith('Cancel');
    await goBack();
    await waitFor(() => expect(staying.mock.lastCall?.[0]).toBe(ASKED));
    expect(router.getPathname()).toBe(BRANCH);
    expect(screen.getByDisplayValue('Alexandria')).toBeOnTheScreen();

    confirmWith('Leave');
    await goBack();
    await waitFor(() => expect(router.getPathname()).toBe(LIST));
  });

  it('leaves at once when everything is as it was', async () => {
    const router = await editBranch();
    await fireEvent.changeText(screen.getByLabelText('City'), ALEX.city ?? '');
    const asked = confirmWith('Cancel');
    await goBack();
    await waitFor(() => expect(router.getPathname()).toBe(LIST));
    expect(asked).not.toHaveBeenCalled();
  });

  it('never asks after saving', async () => {
    const router = await editBranch();
    const asked = confirmWith('Cancel');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    await waitFor(() => expect(router.getPathname()).toBe(LIST));
    expect(asked).not.toHaveBeenCalled();
  });

  it('still asks when saving failed', async () => {
    const refused = { status: 409, data: envelope('version_conflict', 'It has changed.') };
    const router = await editBranch({ 'patch /branches/alex': refused });
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('It has changed.')).toBeOnTheScreen();
    const asked = confirmWith('Cancel');
    await goBack();
    await waitFor(() => expect(asked.mock.lastCall?.[0]).toBe(ASKED));
    expect(router.getPathname()).toBe(BRANCH);
  });

  it('asks only about deleting when the record is deleted', async () => {
    const router = await editBranch();
    const asked = confirmWith('Delete');
    await fireEvent.press(screen.getByRole('button', { name: 'Delete' }));
    await waitFor(() => expect(router.getPathname()).toBe(LIST));
    expect(asked).toHaveBeenCalledTimes(1);
    expect(asked.mock.lastCall?.[0]).not.toBe(ASKED);
  });
});
