import { certificationsApi, qualificationsApi } from '../api/profileApi';
import { createCertificationSchema, createQualificationSchema } from '../schemas/careerSchemas';
import {
  EMPTY_CERTIFICATION,
  EMPTY_QUALIFICATION,
  toCertificationBody,
  toCertificationValues,
  toQualificationBody,
  toQualificationValues,
} from '../utils/careerValues';
import { useEmployeeTab } from './useEmployeeTab';
import { usePartForm } from './usePartForm';
import { afterProfileChange, careerQuery } from './useProfileQueries';

const MANAGE = 'employees.update';

/** An employee's degree or diploma (`employees.update`). */
export function useQualificationFormScreen() {
  const { employeeId, back } = useEmployeeTab('career');
  const api = qualificationsApi(employeeId);
  return usePartForm({
    param: 'qualificationId',
    permission: MANAGE,
    query: careerQuery(employeeId),
    parts: ({ qualifications }) => qualifications,
    send: api,
    remove: api.remove,
    refresh: afterProfileChange(employeeId),
    schema: createQualificationSchema,
    empty: EMPTY_QUALIFICATION,
    toValues: toQualificationValues,
    toBody: toQualificationBody,
    titles: { create: 'employees.qualifications.new', update: 'employees.qualifications.edit' },
    nameOf: ({ title }) => title,
    deleteMessage: 'employees.parts.deleteMessage',
    back,
  });
}

/** An employee's certificate, with the day it runs out (`employees.update`). */
export function useCertificationFormScreen() {
  const { employeeId, back } = useEmployeeTab('career');
  const api = certificationsApi(employeeId);
  return usePartForm({
    param: 'certificationId',
    permission: MANAGE,
    query: careerQuery(employeeId),
    parts: ({ certifications }) => certifications,
    send: api,
    remove: api.remove,
    refresh: afterProfileChange(employeeId),
    schema: createCertificationSchema,
    empty: EMPTY_CERTIFICATION,
    toValues: toCertificationValues,
    toBody: toCertificationBody,
    titles: { create: 'employees.certifications.new', update: 'employees.certifications.edit' },
    nameOf: ({ name }) => name,
    deleteMessage: 'employees.parts.deleteMessage',
    back,
  });
}
