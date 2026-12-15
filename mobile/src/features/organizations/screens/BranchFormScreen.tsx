import { useTranslation } from 'react-i18next';

import { FormScreen, FormSwitch, FormTextField } from '@/components';

import { CodeAndNames } from '../components/CodeAndNames';
import { useBranchFormScreen } from '../hooks/useBranchFormScreen';

/** A new branch, or a branch: the route says which (`/new` or `/[branchId]`). */
export function BranchFormScreen() {
  const { t } = useTranslation();
  const { control, ...screen } = useBranchFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormTextField
        control={control}
        name="address_line"
        label={t('organizations.branches.address')}
        multiline
      />
      <FormTextField control={control} name="city" label={t('organizations.branches.city')} />
      <FormTextField control={control} name="region" label={t('organizations.branches.region')} />
      <FormTextField
        control={control}
        name="country_code"
        label={t('organizations.branches.country')}
        helper={t('organizations.organizations.countryHelper')}
        autoCapitalize="characters"
        maxLength={2}
        ltr
      />
      <FormTextField
        control={control}
        name="phone"
        label={t('organizations.fields.phone')}
        keyboardType="phone-pad"
        ltr
      />
      <FormTextField
        control={control}
        name="email"
        label={t('organizations.fields.email')}
        keyboardType="email-address"
        autoCapitalize="none"
        autoComplete="off"
        ltr
      />
      <FormSwitch
        control={control}
        name="is_headquarters"
        label={t('organizations.branches.headquarters')}
        description={t('organizations.branches.headquartersHelper')}
      />
    </FormScreen>
  );
}
