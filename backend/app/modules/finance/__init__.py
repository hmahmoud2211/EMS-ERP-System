"""`finance`: the ledger's structures and its posting interface (ACCOUNTING_RULES, D-095).

The chart of accounts, journals, fiscal years with their periods, exchange rates, and journal
entries. Modules post through `interface.py`, and people write manual entries; both go through one
posting service. Invoices, payments, banks, budgets, and reports come in Phase 7.
"""
