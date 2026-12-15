import type { AccountSubtype, AccountType } from '../api/structuresApi';

export const ACCOUNT_TYPES = [
  'asset',
  'liability',
  'equity',
  'income',
  'expense',
] as const satisfies readonly AccountType[];

/** The type each subtype belongs to, as the API has it (`finance/enums.py`). Written by subtype,
 * so one that the contract adds can't be missed. */
const TYPE_OF: Record<AccountSubtype, AccountType> = {
  receivable: 'asset',
  bank: 'asset',
  cash: 'asset',
  inventory: 'asset',
  work_in_progress: 'asset',
  fixed_asset: 'asset',
  accumulated_depreciation: 'asset',
  tax_receivable: 'asset',
  other_asset: 'asset',
  payable: 'liability',
  customer_advance: 'liability',
  tax_payable: 'liability',
  payroll_payable: 'liability',
  loan: 'liability',
  other_liability: 'liability',
  capital: 'equity',
  retained_earnings: 'equity',
  opening_balance: 'equity',
  other_equity: 'equity',
  revenue: 'income',
  other_income: 'income',
  cost_of_sales: 'expense',
  operating_expense: 'expense',
  payroll_expense: 'expense',
  depreciation: 'expense',
  other_expense: 'expense',
};

/** The subtypes an account of this type may have. */
export function subtypesOf(type: AccountType): AccountSubtype[] {
  return (Object.keys(TYPE_OF) as AccountSubtype[]).filter((subtype) => TYPE_OF[subtype] === type);
}
