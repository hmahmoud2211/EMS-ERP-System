import type { FormRead, FormSectionData, FormVersionRead } from '../api/formsApi';

const STAMPS = { created_at: '2026-01-01T12:00:00Z', updated_at: '2026-01-01T12:00:00Z' };

/** Synthetic request forms (Rule §25). */
export const FORM: FormRead = {
  id: 'trip',
  code: 'trip',
  name_en: 'Trip (synthetic)',
  name_ar: null,
  active: true,
  version: 3,
  ...STAMPS,
};

export const SECTIONS: FormSectionData[] = [
  {
    key: 'travel',
    title_en: 'Travel',
    title_ar: null,
    fields: [
      {
        key: 'destination',
        type: 'text',
        label_en: 'Destination',
        required: true,
        max_length: 80,
        multiline: false,
      },
      {
        key: 'transport',
        type: 'select',
        label_en: 'Transport',
        required: false,
        options: [
          { value: 'car', label_en: 'Car' },
          { value: 'plane', label_en: 'Plane' },
        ],
        searchable: false,
      },
    ],
  },
  {
    key: 'money',
    title_en: 'Money',
    title_ar: null,
    fields: [
      {
        key: 'fare',
        type: 'currency',
        label_en: 'Fare',
        required: false,
        currencies: ['EGP'],
        is_amount: true,
        visible_when: { field: 'transport', op: 'in', value: ['plane'] },
      },
    ],
  },
];

export const DRAFT: FormVersionRead = {
  id: 'f2',
  form_definition_id: 'trip',
  version_no: 2,
  status: 'draft',
  published_at: null,
  published_by_id: null,
  created_at: STAMPS.created_at,
  sections: SECTIONS,
};

export const PUBLISHED: FormVersionRead = {
  ...DRAFT,
  id: 'f1',
  version_no: 1,
  status: 'published',
  published_at: '2026-02-01T09:00:00Z',
};
