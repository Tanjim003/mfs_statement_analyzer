import { createContext, useContext } from 'react'
import { formatMoney, money, moneyCompact, moneyWhole } from './format'

const HIDDEN = '৳ ••••'

/** Whether amounts are hidden. Lives in memory only, so it resets on reload. */
export const AmountsContext = createContext({ hidden: false, toggle: () => {} })

/** The money formatters, returning dots while amounts are hidden. Use these in components. */
export function useMoney() {
  const { hidden } = useContext(AmountsContext)
  if (!hidden) return { hidden, formatMoney, money, moneyWhole, moneyCompact }
  const mask = () => HIDDEN
  return { hidden, formatMoney: mask, money: mask, moneyWhole: mask, moneyCompact: () => '••' }
}
