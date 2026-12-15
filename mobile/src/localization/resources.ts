import arCommon from './locales/ar/common.json';
import enCommon from './locales/en/common.json';

/** Translation namespaces, one per module (Rule §18). A test keeps Arabic and English in step. */
export const NAMESPACES = ['common'] as const;
export type Namespace = (typeof NAMESPACES)[number];

export const resources = {
  en: { common: enCommon },
  ar: { common: arCommon },
} as const;
