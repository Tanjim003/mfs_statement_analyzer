// Mirrors the backend response models (backend/app/models/transaction.py).
// Money is sent as decimal strings, e.g. "1500.00", to avoid float rounding.

export type TransactionResponse = {
  date: string
  time: string
  transaction_type: string
  description: string
  category: string
  amount: string
  fee: string
  balance: string | null
  /** Does this row add up with the statement's running balance? mismatch = maybe misread */
  balance_check: 'ok' | 'mismatch' | 'unchecked'
}

export type CategoryTotal = { category: string; amount: string; share: number; count: number }
export type MerchantTotal = { name: string; amount: string; count: number }
export type Expense = { date: string; title: string; category: string; amount: string }
export type DailyTotal = { date: string; money_in: string; money_out: string }
export type MonthlyTotal = { month: string; money_in: string; money_out: string }
export type WeekdayTotal = { weekday: string; money_out: string }

export type StatementSummary = {
  period_start: string | null
  period_end: string | null
  days: number
  total_in: string
  total_out: string
  total_fees: string
  net: string
  closing_balance: string | null
  average_daily_spend: string
  biggest_spending_day: DailyTotal | null
  spending_by_category: CategoryTotal[]
  top_merchants: MerchantTotal[]
  top_expenses: Expense[]
  daily: DailyTotal[]
  monthly: MonthlyTotal[]
  by_weekday: WeekdayTotal[]
}

export type AnalyzeResponse = {
  transactions: TransactionResponse[]
  summary: StatementSummary
}
