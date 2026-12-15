import type { TFunction } from 'i18next';
import type { Path } from 'react-hook-form';
import { z } from 'zod';

import { type Branding, isHexColor } from '@/theme';

import type { BrandingRead, BrandingUpdate } from '../api/settingsApi';

/** `#RRGGBB`, or empty for the app's own colour. */
export interface BrandingValues {
  primary_color: string;
  secondary_color: string;
}

export const BRANDING_FIELDS: readonly Path<BrandingValues>[] = [
  'primary_color',
  'secondary_color',
];

/** No colour typed: the app keeps its own. */
const APP_COLOR = '';

export const EMPTY_BRANDING: BrandingValues = {
  primary_color: APP_COLOR,
  secondary_color: APP_COLOR,
};

function color(t: TFunction) {
  return z
    .string()
    .refine(
      (text) => text.trim() === '' || isHexColor(text.trim()),
      t('settings.branding.invalid'),
    );
}

export function brandingSchema(t: TFunction): z.ZodType<BrandingValues, BrandingValues> {
  return z.object({ primary_color: color(t), secondary_color: color(t) });
}

/** A colour as the API takes it: upper case, or null for the app's own. */
function toColor(text: string): string | null {
  const value = text.trim();
  return isHexColor(value) ? value.toUpperCase() : null;
}

export function toBrandingValues(branding: BrandingRead): BrandingValues {
  return {
    primary_color: branding.primary_color ?? APP_COLOR,
    secondary_color: branding.secondary_color ?? APP_COLOR,
  };
}

export function toBrandingBody(values: BrandingValues): BrandingUpdate {
  return {
    primary_color: toColor(values.primary_color),
    secondary_color: toColor(values.secondary_color),
  };
}

/** The colours as typed so far, for the preview; one not yet valid shows the app's own. */
export function toDraftBranding(values: BrandingValues): Branding {
  return {
    primaryColor: toColor(values.primary_color),
    secondaryColor: toColor(values.secondary_color),
  };
}
