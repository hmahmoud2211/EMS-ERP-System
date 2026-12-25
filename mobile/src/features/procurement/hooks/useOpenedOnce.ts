import { useState } from 'react';

/** The record that a form is about, as it was when it opened: saving the form changes the record,
 * which may then be nothing to open a form on any more. Null until one that `opens` it is read. */
export function useOpenedOnce<Item extends { id: string }>(
  record: Item | undefined,
  opens: (record: Item) => boolean,
): Item | null {
  const [opened, setOpened] = useState<Item | null>(null);
  if (record && opened?.id !== record.id && opens(record)) {
    setOpened(record);
    return record;
  }
  return opened !== null && (!record || record.id === opened.id) ? opened : null;
}
