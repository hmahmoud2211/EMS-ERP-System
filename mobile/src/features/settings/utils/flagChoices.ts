import type { FlagChoice } from '../api/settingsApi';

/** A flag's choice as a select's value: `inherit` follows the level above. */
export type FlagOption = 'inherit' | 'on' | 'off';

export function toFlagOption(choice: FlagChoice): FlagOption {
  if (choice === null) return 'inherit';
  return choice ? 'on' : 'off';
}

export function toFlagChoice(option: FlagOption): FlagChoice {
  return option === 'inherit' ? null : option === 'on';
}
