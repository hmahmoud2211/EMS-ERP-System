import { type Control, useFieldArray } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { AppButton, AppCard, AppText } from '@/components';
import { useFormatters } from '@/localization';

import { MAX_EMERGENCY_CONTACTS } from '../constants/choices';
import type { EmergencyContactsValues } from '../schemas/personalSchemas';
import { EMPTY_EMERGENCY_CONTACT } from '../utils/personalValues';
import { EmergencyContactFields } from './EmergencyContactFields';

/** The emergency contacts of somebody who joins: none, or up to five. */
export function EmergencyContactRows({ control }: { control: Control<EmergencyContactsValues> }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const { fields, append, remove } = useFieldArray({ control, name: 'emergency_contacts' });
  return (
    <>
      <AppText tone="secondary">
        {t('employees.onboarding.contactsIntro', { max: format.number(MAX_EMERGENCY_CONTACTS) })}
      </AppText>
      {fields.map((field, index) => (
        <AppCard
          key={field.id}
          title={t('employees.contacts.numbered', { number: format.number(index + 1) })}
        >
          <EmergencyContactFields control={control} prefix={`emergency_contacts.${index}.`} />
          <AppButton
            label={t('employees.contacts.remove')}
            onPress={() => remove(index)}
            variant="secondary"
          />
        </AppCard>
      ))}
      {fields.length < MAX_EMERGENCY_CONTACTS && (
        <AppButton
          label={t('employees.contacts.add')}
          icon="plus"
          onPress={() => append(EMPTY_EMERGENCY_CONTACT, { shouldFocus: false })}
          variant="secondary"
        />
      )}
    </>
  );
}
