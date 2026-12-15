import type { FormFieldData, FormSectionData } from '../api/formsApi';
import {
  addField,
  moveField,
  moveSection,
  newKey,
  removeField,
  replaceField,
} from '../utils/sections';
import { SECTIONS } from './formFixtures';

const NOTE: FormFieldData = { key: 'note', type: 'date', label_en: 'Note', required: false };
const shape = (sections: readonly FormSectionData[] | null) =>
  sections?.map((section) => `${section.key}: ${section.fields.map((f) => f.key).join(' ')}`);

describe('keys for what is new', () => {
  it.each([
    ['Cost center', [], 'cost_center'],
    ['Cost center', ['cost_center'], 'cost_center_2'],
    ['Cost center', ['cost_center', 'cost_center_2'], 'cost_center_3'],
    ['  24h notice (days) ', [], 'h_notice_days'],
    ['سبب الطلب', [], 'field_1'],
    ['', ['field_1'], 'field_2'],
  ])('come from the label %p when %p are taken: %p', (label, taken, expected) => {
    expect(newKey(label, 'field', taken)).toBe(expected);
  });

  it('are never longer than the API takes', () => {
    const long = newKey('a very long label that goes on and on and on', 'field', []);
    expect(newKey('a very long label that goes on and on and on', 'field', [long])).toMatch(
      /^[a-z][a-z0-9_]{0,39}$/,
    );
  });
});

describe('a form’s sections', () => {
  it('take a field at the end of one, or in a new one', () => {
    expect(shape(addField(SECTIONS, NOTE, 'travel'))).toEqual([
      'travel: destination transport note',
      'money: fare',
    ]);
    expect(shape(addField(SECTIONS, NOTE, { key: 'more' }))).toEqual([
      'travel: destination transport',
      'money: fare',
      'more: note',
    ]);
  });

  it('keep every other field as it was when one changes', () => {
    const changed = { ...NOTE, key: 'transport' };
    const [travel, money] = replaceField(SECTIONS, changed);
    expect(travel?.fields).toEqual([SECTIONS[0]?.fields[0], changed]);
    expect(money).toEqual(SECTIONS[1]);
  });

  it('go with their last field', () => {
    expect(shape(removeField(SECTIONS, 'destination'))).toEqual([
      'travel: transport',
      'money: fare',
    ]);
    expect(shape(removeField(SECTIONS, 'fare'))).toEqual(['travel: destination transport']);
  });

  it('move a field by one place, and over the edge into the next section', () => {
    expect(shape(moveField(SECTIONS, 'transport', 'earlier'))).toEqual([
      'travel: transport destination',
      'money: fare',
    ]);
    expect(shape(moveField(SECTIONS, 'transport', 'later'))).toEqual([
      'travel: destination',
      'money: transport fare',
    ]);
    // The section it leaves empty goes.
    expect(shape(moveField(SECTIONS, 'fare', 'earlier'))).toEqual([
      'travel: destination transport fare',
    ]);
    expect(moveField(SECTIONS, 'destination', 'earlier')).toBeNull();
    expect(moveField(SECTIONS, 'fare', 'later')).toBeNull();
    expect(moveField(SECTIONS, 'gone', 'later')).toBeNull();
  });

  it('move by one place too', () => {
    expect(shape(moveSection(SECTIONS, 'money', 'earlier'))).toEqual([
      'money: fare',
      'travel: destination transport',
    ]);
    expect(moveSection(SECTIONS, 'money', 'later')).toBeNull();
    expect(moveSection(SECTIONS, 'travel', 'earlier')).toBeNull();
    expect(moveSection(SECTIONS, 'gone', 'earlier')).toBeNull();
  });
});
