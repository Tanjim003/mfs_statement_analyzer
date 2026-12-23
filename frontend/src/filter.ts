import { toMinorUnits } from './format'
import type { TransactionResponse } from './types'

/** Which transactions Activity shows. null = all of them. */
export type Filter = 'in' | 'out' | 'review' | { category: string } | null

// The backend adds up every fee under this name (FEES_CATEGORY in insights.py).
// It is not a category any single transaction has.
const FEES_CATEGORY = 'Fees'

/** Same rules as build_summary() in the backend, so a filtered list matches the total that was tapped. */
export function matchesFilter(transaction: TransactionResponse, filter: Filter): boolean {
  if (filter === null) return true
  if (filter === 'review') return transaction.balance_check === 'mismatch'
  const amount = toMinorUnits(transaction.amount)
  const hasFee = toMinorUnits(transaction.fee) > 0n
  if (filter === 'in') return amount > 0n
  if (filter === 'out') return amount < 0n || hasFee // "Money out" includes fees
  if (filter.category === FEES_CATEGORY) return hasFee
  return amount < 0n && transaction.category === filter.category
}
