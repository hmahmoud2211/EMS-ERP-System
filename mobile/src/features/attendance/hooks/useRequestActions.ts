import { router } from 'expo-router';

import { useSentRecord } from '@/features/approvals';

import {
  type CorrectionRead,
  correctionsApi,
  overtimeApi,
  type OvertimeRead,
} from '../api/requestsApi';
import { REQUEST_KINDS, type RequestKind } from '../constants/requestKinds';
import { AFTER_REQUEST_CHANGE } from './useAttendanceQueries';

const APIS = { corrections: correctionsApi, overtime: overtimeApi };

/** The approval of a correction or of overtime, and what whoever asked may still do. */
export function useRequestActions(kind: RequestKind, request: CorrectionRead | OvertimeRead) {
  const routes = REQUEST_KINDS[kind];
  return useSentRecord({
    record: request,
    withdraw: ({ id, ...body }, headers): Promise<unknown> =>
      APIS[kind].act(id, 'cancel', body, headers),
    refresh: AFTER_REQUEST_CHANGE,
    onChange: (id) => router.push({ pathname: routes.edit, params: { [routes.param]: id } }),
  });
}
