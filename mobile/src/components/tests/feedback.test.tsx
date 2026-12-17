import { onlineManager } from '@tanstack/react-query';
import { act, fireEvent, renderHook, screen } from '@testing-library/react-native';
import { AccessibilityInfo, Alert, type AlertButton } from 'react-native';

import {
  ActionBar,
  AppButton,
  AppText,
  ListSkeleton,
  ScreenContainer,
  TOAST_DURATION_MS,
  ToastProvider,
  useToast,
} from '@/components';
import { useConfirm } from '@/hooks/useConfirm';
import { I18nProvider } from '@/localization';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

describe('ToastProvider', () => {
  beforeEach(() => jest.useFakeTimers());
  afterEach(() => {
    jest.useRealTimers();
    jest.restoreAllMocks();
  });

  function Saver() {
    const toast = useToast();
    return (
      <>
        <AppButton label="Save" onPress={() => toast('Saved.')} />
        <AppButton label="Send" onPress={() => toast('Sent.')} />
      </>
    );
  }

  const wait = (ms: number) => act(async () => jest.advanceTimersByTime(ms));

  it('shows a message, announces it, and lets it go', async () => {
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility');
    await renderWithProviders(
      <ToastProvider>
        <Saver />
      </ToastProvider>,
    );

    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(screen.getByRole('alert')).toHaveAccessibleName('Saved.');
    expect(announce).toHaveBeenCalledWith('Saved.');

    await wait(TOAST_DURATION_MS - 1);
    expect(screen.getByRole('alert')).toBeOnTheScreen();
    await wait(1);
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('replaces the message on screen and gives the new one its full time', async () => {
    await renderWithProviders(
      <ToastProvider>
        <Saver />
      </ToastProvider>,
    );

    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    await wait(TOAST_DURATION_MS - 500);
    await fireEvent.press(screen.getByRole('button', { name: 'Send' }));
    expect(screen.getAllByRole('alert')).toHaveLength(1);
    expect(screen.getByRole('alert')).toHaveAccessibleName('Sent.');

    await wait(1_000);
    expect(screen.getByRole('alert')).toHaveAccessibleName('Sent.');
    await wait(TOAST_DURATION_MS);
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('needs its provider', async () => {
    jest.spyOn(console, 'error').mockImplementation(() => undefined);
    await expect(renderHook(() => useToast())).rejects.toThrow('useToast needs ToastProvider.');
  });
});

describe('useConfirm', () => {
  afterEach(() => jest.restoreAllMocks());

  async function ask(destructive?: boolean) {
    const alert = jest.spyOn(Alert, 'alert').mockImplementation(() => undefined);
    const { result } = await renderHook(() => useConfirm(), {
      wrapper: ({ children }) => <I18nProvider language="en">{children}</I18nProvider>,
    });
    const answer = result.current({
      title: 'Sign out?',
      message: 'You will need to sign in again.',
      confirmLabel: 'Sign out',
      destructive,
    });
    const [title, message, buttons, options] = alert.mock.calls[0]!;
    return { answer, title, message, buttons: buttons as AlertButton[], options };
  }

  it('asks with a verb for the action, and resolves true when confirmed', async () => {
    const { answer, title, message, buttons } = await ask(true);

    expect([title, message]).toEqual(['Sign out?', 'You will need to sign in again.']);
    expect(buttons.map(({ text, style }) => [text, style])).toEqual([
      ['Cancel', 'cancel'],
      ['Sign out', 'destructive'],
    ]);
    buttons[1]!.onPress!();
    await expect(answer).resolves.toBe(true);
  });

  it('resolves false when cancelled', async () => {
    const { answer, buttons } = await ask();

    expect(buttons[1]!.style).toBe('default');
    buttons[0]!.onPress!();
    await expect(answer).resolves.toBe(false);
  });

  it('resolves false when dismissed by tapping outside', async () => {
    const { answer, options } = await ask();

    expect(options?.cancelable).toBe(true);
    options!.onDismiss!();
    await expect(answer).resolves.toBe(false);
  });
});

describe('ScreenContainer', () => {
  afterEach(() => act(() => onlineManager.setOnline(true)));

  it('keeps an action bar under the content', async () => {
    const onPress = jest.fn();
    await renderWithProviders(
      <ScreenContainer
        footer={
          <ActionBar>
            <AppButton label="Save" onPress={onPress} />
          </ActionBar>
        }
      >
        <AppText>Body</AppText>
      </ScreenContainer>,
    );

    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(onPress).toHaveBeenCalledTimes(1);
    expect(screen.getByText('Body')).toBeOnTheScreen();
  });

  it('shows the offline banner while the device is offline', async () => {
    await renderWithProviders(
      <ScreenContainer>
        <AppText>Body</AppText>
      </ScreenContainer>,
    );
    expect(screen.queryByRole('alert')).toBeNull();

    await act(() => onlineManager.setOnline(false));
    expect(screen.getByRole('alert')).toHaveAccessibleName(
      "You're offline. What you see may be out of date, and changes can't be sent.",
    );

    await act(() => onlineManager.setOnline(true));
    expect(screen.queryByRole('alert')).toBeNull();
  });
});

describe('ListSkeleton', () => {
  beforeEach(() => jest.useFakeTimers());
  afterEach(() => jest.useRealTimers());

  it('waits a moment before drawing rows, so a quick answer never flashes it', async () => {
    await renderWithProviders(<ListSkeleton rows={3} />);
    const skeleton = () => screen.getByRole('progressbar', { name: 'Loading' });
    expect(skeleton().children).toHaveLength(0);

    await act(async () => jest.advanceTimersByTime(300));
    const [rows] = skeleton().children as ReturnType<typeof skeleton>[];
    expect(rows!.children).toHaveLength(3);
  });
});
