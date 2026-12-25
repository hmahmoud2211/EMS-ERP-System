import type { Bootstrap } from '@/api';
import { meetsRequirement, type PermissionRequirement } from './permissions';

/** What a widget of Home or a quick action needs before it shows (Rule §4); the API still checks
 * each request. */
export interface EntryRequirement {
  permissions?: PermissionRequirement;
  /** Of those, one that has to reach a whole branch: what a warehouse holds is no person's or
   * department's, so a narrower grant would always count none (PERMISSIONS §3). */
  reachesBranch?: string;
  /** A module the organization must have on, with its flag (MODULE_REGISTRY §1). */
  module?: string;
  /** A feature flag that must be on. */
  flag?: string;
  /** Something of the user's own, which somebody who is no employee has none of. */
  own?: OwnRecord;
}

/** The modules that keep records of the user's own work. */
export type OwnRecord = 'attendance' | 'leave' | 'timesheets';
export type OwnRecords = Record<OwnRecord, boolean>;

type Access = Pick<Bootstrap, 'modules' | 'feature_flags' | 'permissions'>;

const BRANCH_OR_WIDER = new Set(['branch', 'organization', 'all']);

const isOn = (module: string, { modules, feature_flags: flags }: Access) =>
  modules.includes(module) && flags[`module.${module}`] !== false;

export function canShowEntry(
  requires: EntryRequirement | undefined,
  access: Access,
  own: OwnRecords,
): boolean {
  if (!requires) return true;
  if (requires.module !== undefined && !isOn(requires.module, access)) return false;
  if (requires.own !== undefined && !own[requires.own]) return false;
  if (requires.flag !== undefined && access.feature_flags[requires.flag] !== true) return false;
  const { reachesBranch } = requires;
  if (
    reachesBranch !== undefined &&
    !BRANCH_OR_WIDER.has(access.permissions[reachesBranch] ?? '')
  ) {
    return false;
  }
  return meetsRequirement(access.permissions, requires.permissions ?? {});
}
