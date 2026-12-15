import arCommon from './locales/ar/common.json';
import arUsers from './locales/ar/users.json';
import enCommon from './locales/en/common.json';
import enUsers from './locales/en/users.json';

/**
 * The translations (Rule §18). Each administration module keeps its own file, merged under the
 * module's key (`t('users.title')`); the shared texts are in `common.json`. A test keeps Arabic
 * and English in step.
 */
export const NAMESPACES = ['common'] as const;
export type Namespace = (typeof NAMESPACES)[number];

export const resources = {
  en: { common: { ...enCommon, users: enUsers } },
  ar: { common: { ...arCommon, users: arUsers } },
} as const;
