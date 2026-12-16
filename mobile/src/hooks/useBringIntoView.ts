import { createContext, useContext } from 'react';
import type { HostInstance } from 'react-native';

/** Set by a scrolling `ScreenContainer`; elsewhere, such as in a sheet, there is nowhere to go. */
export const BringIntoViewContext = createContext<(part: HostInstance) => void>(() => undefined);

/** Scrolls the screen to a part of it, unless it is in view already. */
export const useBringIntoView = () => useContext(BringIntoViewContext);
