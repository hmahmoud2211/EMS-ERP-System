import { createContext } from 'react';

import type { AppIconName } from '@/constants/icons';

/** The icon of a list's kind of record, which `DataList` gives its rows: a `ListItem` without an
 * icon or an avatar of its own shows it. */
export const RowIconContext = createContext<AppIconName | undefined>(undefined);
