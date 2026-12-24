import type { QueryKey } from '@tanstack/react-query';
import { useState } from 'react';

import { type ReasonSheetProps, useToast } from '@/components';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';

import { MAX_NOTE } from '../constants/procurement';

export interface ReasonSheetOptions<About> extends Omit<
  ReasonSheetProps,
  'visible' | 'onClose' | 'onSubmit' | 'title' | 'message'
> {
  /** `about` is what the sheet was opened for: plain data, such as an id with its version. */
  send: (about: About, text: string | null, headers: ActionHeaders) => Promise<unknown>;
  refresh: readonly QueryKey[];
  /** Translated, as a question; it may name what the sheet is about. */
  title: string | ((about: About) => string);
  message: string | ((about: About) => string);
  /** Translated: what it says once it worked. */
  done: string;
}

/** An action that asks for a note or a reason first, such as rejecting a bank account: `open` it
 * with what it is about, and give `sheet` to a `ReasonSheet`. */
export function useReasonSheet<About>({
  send,
  refresh,
  title,
  message,
  done,
  ...texts
}: ReasonSheetOptions<About>) {
  const toast = useToast();
  const [about, setAbout] = useState<{ value: About } | null>(null);
  const [heading, setHeading] = useState({ title: '', message: '' });
  const mutation = useStepUpMutation(
    (sent: { about: About; text: string | null }, headers) => send(sent.about, sent.text, headers),
    refresh,
  );
  const sheet: ReasonSheetProps = {
    maxLength: MAX_NOTE,
    ...texts,
    // It keeps what it says while it closes.
    ...heading,
    visible: about !== null,
    onClose: () => setAbout(null),
    onSubmit: async (text) => {
      if (!about) return;
      await mutation.mutateAsync({ about: about.value, text });
      setAbout(null);
      toast(done);
    },
  };
  const open = (value: About) => {
    const say = (text: string | ((about: About) => string)) =>
      typeof text === 'function' ? text(value) : text;
    setHeading({ title: say(title), message: say(message) });
    setAbout({ value });
  };
  return { open, sheet };
}
