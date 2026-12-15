import { Alert, type AlertButton } from 'react-native';

/** Answers every confirmation by pressing the button named `label`. Undone by
 * `jest.restoreAllMocks()`. */
export function confirmWith(label: string) {
  return jest
    .spyOn(Alert, 'alert')
    .mockImplementation((_title, _message, buttons?: AlertButton[]) => {
      buttons?.find((button) => button.text === label)?.onPress?.();
    });
}
