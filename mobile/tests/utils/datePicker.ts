import { fireEvent, screen } from '@testing-library/react-native';

/** Picks a day or a time in the open date sheet, as the iOS picker sends it. */
export const pickOnIos = (date: Date) =>
  fireEvent(screen.getByTestId('date-field-picker'), 'change', {
    nativeEvent: { timestamp: date.getTime(), utcOffset: 0 },
  });

/** Opens a date field by its accessible name, picks, and closes its sheet. */
export async function pickDate(name: string, date: Date) {
  await fireEvent.press(screen.getByRole('button', { name }));
  await pickOnIos(date);
  await fireEvent.press(screen.getByRole('button', { name: 'Done' }));
}
