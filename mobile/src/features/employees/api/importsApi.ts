import { fileImportApi, type Schema } from '@/api';

export type ImportCheckRead = Schema<'EmployeeImportCheck'>;
export type ImportIssue = Schema<'ImportIssue'>;

/** Importing employees from a file already uploaded for it (D-112). */
export const importsApi = fileImportApi<ImportCheckRead>('/employee-imports');
