import type { TFunction } from 'i18next';
import type { Path } from 'react-hook-form';
import { z } from 'zod';

import { type Branding, isHexColor } from '@/theme';
import { type UploadItem, uploadedIds } from '@/utils/uploads';
import { uploadedFiles } from '@/validation/uploads';

import type { BrandingRead, BrandingUpdate } from '../api/settingsApi';

/** `#RRGGBB`, or empty for the app's own colour; and the logo documents show (D-127). */
export interface BrandingValues {
  primary_color: string;
  secondary_color: string;
  logo: UploadItem[];
}

/** What the logo is uploaded for: it decides the types allowed (JPEG, PNG, WebP). */
export const LOGO_PURPOSE = 'settings.logo';

export const BRANDING_FIELDS: readonly Path<BrandingValues>[] = [
  'primary_color',
  'secondary_color',
  'logo',
];

/** No colour typed: the app keeps its own. */
const APP_COLOR = '';

export const EMPTY_BRANDING: BrandingValues = {
  primary_color: APP_COLOR,
  secondary_color: APP_COLOR,
  logo: [],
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
  return z.object({
    primary_color: color(t),
    secondary_color: color(t),
    logo: uploadedFiles(t),
  });
}

/** A colour as the API takes it: upper case, or null for the app's own. */
function toColor(text: string): string | null {
  const value = text.trim();
  return isHexColor(value) ? value.toUpperCase() : null;
}

/** The API gives only the logo's id, so the form calls it `logoName`. */
export function toBrandingValues(branding: BrandingRead, logoName: string): BrandingValues {
  const id = branding.logo_file_id;
  return {
    primary_color: branding.primary_color ?? APP_COLOR,
    secondary_color: branding.secondary_color ?? APP_COLOR,
    logo: id === null ? [] : [{ key: id, fileId: id, name: logoName, size: null, state: 'done' }],
  };
}

/** The logo to set, `null` to take it off, or `undefined` when it stays as it is. */
export function logoChange(
  values: BrandingValues,
  branding?: BrandingRead,
): string | null | undefined {
  const id = uploadedIds(values.logo)[0] ?? null;
  return id === (branding?.logo_file_id ?? null) ? undefined : id;
}

export function toBrandingBody(values: BrandingValues): BrandingUpdate {
  return {
    primary_color: toColor(values.primary_color),
    secondary_color: toColor(values.secondary_color),
  };
}

/** The colours as typed so far, for the preview; one not yet valid shows the app's own. */
export function toDraftBranding(
  values: Pick<BrandingValues, 'primary_color' | 'secondary_color'>,
): Branding {
  return {
    primaryColor: toColor(values.primary_color),
    secondaryColor: toColor(values.secondary_color),
  };
}
