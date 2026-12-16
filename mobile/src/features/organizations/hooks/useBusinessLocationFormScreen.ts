import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useStatusActions } from '@/hooks/useStatusActions';
import { useLocalizedName } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { orNull, toWholeNumber } from '@/validation/fields';
import { withRenamedFields } from '@/validation/renameApiFields';

import { type BusinessLocationRead, businessLocationsApi } from '../api/structureApi';
import {
  type BusinessLocationValues,
  createBusinessLocationSchema,
} from '../schemas/structureSchemas';
import { readCoordinates } from '../utils/coordinates';
import { businessLocations } from './useStructureQueries';
import { useBranchSource } from './useStructureSources';

const MANAGE = 'organizations.locations.manage';
const EMPTY: BusinessLocationValues = {
  code: '',
  name_en: '',
  name_ar: '',
  branch_id: null,
  address_line: '',
  coordinates: '',
  radius_meters: '',
};

const toValues = (place: BusinessLocationRead): BusinessLocationValues => ({
  code: place.code,
  name_en: place.name_en ?? '',
  name_ar: place.name_ar ?? '',
  branch_id: place.branch?.id ?? null,
  address_line: place.address_line ?? '',
  coordinates: [place.latitude, place.longitude].filter(Boolean).join(', '),
  radius_meters: place.radius_meters === null ? '' : String(place.radius_meters),
});

const toBody = ({ coordinates, radius_meters, ...values }: BusinessLocationValues) => ({
  ...values,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
  address_line: orNull(values.address_line),
  ...(readCoordinates(coordinates) ?? { latitude: null, longitude: null }),
  radius_meters: toWholeNumber(radius_meters),
});
type Body = ReturnType<typeof toBody>;

const toField = (field: string) => (/^l(at|ong)itude$/.test(field) ? 'coordinates' : field);
const send = {
  create: (body: Body, headers?: Record<string, string>) =>
    withRenamedFields(businessLocationsApi.create(body, headers), toField),
  update: (id: string, body: Body & { version: number }) =>
    withRenamedFields(businessLocationsApi.update(id, body), toField),
};
const done = () => goBack(ROUTES.businessLocations);

/** A new place of work, or one's names, position, and status. */
export function useBusinessLocationFormScreen() {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const { form, record, screen } = useRecordForm({
    param: 'locationId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: businessLocations.useOne,
    send,
    refresh: [businessLocations.keys.all],
    schema: createBusinessLocationSchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: Object.keys(EMPTY) as (keyof BusinessLocationValues)[],
    titles: {
      create: 'organizations.businessLocations.new',
      update: 'organizations.businessLocations.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: done,
  });
  const actions = useStatusActions({
    api: businessLocationsApi,
    refresh: businessLocations.keys.all,
    record,
    name: record ? name(record.name_en, record.name_ar) : '',
    allowed: can(MANAGE),
    deletable: true,
    onDeleted: done,
  });
  const branch = record?.branch;
  return {
    screen: { ...screen, actions },
    control: form.control,
    branches: useBranchSource(),
    branchName: branch ? name(branch.name_en, branch.name_ar) : null,
  };
}
