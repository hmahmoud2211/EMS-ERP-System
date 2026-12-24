import { apiClient, resourceApi, type Schema } from '@/api';

export type SupplierListItem = Schema<'SupplierListItem'>;
export type SupplierRead = Schema<'SupplierRead'>;
export type SupplierSummary = Schema<'SupplierSummary'>;
export type SupplierApproval = Schema<'SupplierApproval'>;
export type SupplierPerformance = Schema<'SupplierPerformance'>;
export type SupplierCategoryRead = Schema<'SupplierCategoryRead'>;
export type SupplierContactRead = Schema<'SupplierContactRead'>;
export type SupplierEvaluationRead = Schema<'SupplierEvaluationRead'>;
export type SupplierPriceRead = Schema<'SupplierPriceRead'>;
export type SupplierBankAccountRead = Schema<'SupplierBankAccountRead'>;

/** Suppliers and what they are sorted into (D-166). Used only through this feature's hooks
 * (Rule §8). */
export const suppliersApi = resourceApi<
  SupplierListItem,
  SupplierRead,
  Schema<'SupplierCreate'>,
  Schema<'SupplierUpdate'>
>('/suppliers');

export const supplierCategoriesApi = resourceApi<
  SupplierCategoryRead,
  SupplierCategoryRead,
  Schema<'SupplierCategoryCreate'>,
  Schema<'SupplierCategoryUpdate'>
>('/supplier-categories');

const ofSupplier = (supplierId: string, part: string) =>
  `/suppliers/${encodeURIComponent(supplierId)}/${part}`;

/** The people to talk to at a supplier. They come all together, the primary one first. */
export function supplierContactsApi(supplierId: string) {
  const url = ofSupplier(supplierId, 'contacts');
  return {
    ...resourceApi<
      SupplierContactRead,
      SupplierContactRead,
      Schema<'SupplierContactCreate'>,
      Schema<'SupplierContactUpdate'>
    >(url),
    async all(signal?: AbortSignal): Promise<SupplierContactRead[]> {
      const { data } = await apiClient.get<Schema<'SupplierContactList'>>(url, { signal });
      return data.items;
    },
  };
}

/** How a supplier did, the latest first. */
export const evaluationsApi = (supplierId: string) =>
  resourceApi<
    SupplierEvaluationRead,
    SupplierEvaluationRead,
    Schema<'SupplierEvaluationCreate'>,
    never
  >(ofSupplier(supplierId, 'evaluations'));

/** What suppliers ask for their products (`procurement.prices.view`). */
export const supplierPricesApi = resourceApi<
  SupplierPriceRead,
  SupplierPriceRead,
  Schema<'SupplierPriceCreate'>,
  Schema<'SupplierPriceUpdate'>
>('/supplier-prices');

const BANK_ACCOUNTS = '/supplier-bank-accounts';

/** The accounts suppliers are paid to: asked for by one person, approved by another (SoD-09). */
export const supplierBankAccountsApi = {
  ...resourceApi<
    SupplierBankAccountRead,
    SupplierBankAccountRead,
    Schema<'SupplierBankAccountCreate'>,
    never
  >(BANK_ACCOUNTS),
  /** The number in full; the API records each time it is read. */
  async number(accountId: string): Promise<string> {
    const url = `${BANK_ACCOUNTS}/${encodeURIComponent(accountId)}/number`;
    const { data } = await apiClient.get<Schema<'BankAccountNumberRead'>>(url);
    return data.number;
  },
};
