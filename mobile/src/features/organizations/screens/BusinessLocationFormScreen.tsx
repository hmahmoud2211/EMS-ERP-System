import { useTranslation } from 'react-i18next';

import {
  CodeAndNames,
  FormRecordPicker,
  FormScreen,
  FormSection,
  FormTextField,
} from '@/components';

import { useBusinessLocationFormScreen } from '../hooks/useBusinessLocationFormScreen';

/** A new place of work, or one: its names, where it is, and how far around it counts. */
export function BusinessLocationFormScreen() {
  const { t } = useTranslation();
  const { screen, control, branches, branchName } = useBusinessLocationFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormRecordPicker
        control={control}
        name="branch_id"
        label={t('organizations.businessLocations.branch')}
        helper={t('organizations.businessLocations.branchHelper')}
        source={branches}
        valueLabel={branchName}
        clearable
      />
      <FormTextField
        control={control}
        name="address_line"
        label={t('organizations.branches.address')}
        multiline
      />
      <FormSection title={t('organizations.businessLocations.onTheMap')}>
        <FormTextField
          control={control}
          name="coordinates"
          label={t('organizations.businessLocations.coordinates')}
          helper={t('organizations.businessLocations.coordinatesHelper')}
          autoCapitalize="none"
          autoComplete="off"
          ltr
        />
        <FormTextField
          control={control}
          name="radius_meters"
          label={t('organizations.businessLocations.radius')}
          helper={t('organizations.businessLocations.radiusHelper')}
          keyboardType="number-pad"
          maxLength={4}
        />
      </FormSection>
    </FormScreen>
  );
}
