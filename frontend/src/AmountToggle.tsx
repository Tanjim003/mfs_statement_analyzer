import { useContext } from 'react'
import { Eye, EyeOff } from 'lucide-react'
import { AmountsContext } from './amounts'

export function AmountToggle() {
  const { hidden, toggle } = useContext(AmountsContext)
  const Icon = hidden ? EyeOff : Eye
  return (
    <button className="amount-toggle" onClick={toggle} aria-label="Hide amounts" aria-pressed={hidden}>
      <Icon size={20} />
    </button>
  )
}
