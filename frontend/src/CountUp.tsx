import { useEffect, useState } from 'react'

const DURATION_MS = 800
// Values already counted up, by the object they belong to: plays once per statement,
// not on every visit to Home. A WeakSet doesn't keep the statement in memory.
const played = new WeakSet<object>()

/** Counts from zero up to `value` (integer paisa, so no float rounding). */
export function CountUp({ value, owner, format }: { value: bigint; owner: object; format: (value: bigint) => string }) {
  const [shown, setShown] = useState(() => {
    const skip = played.has(owner) || matchMedia('(prefers-reduced-motion: reduce)').matches
    return skip ? value : 0n
  })

  useEffect(() => {
    if (played.has(owner) || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    let frame = 0
    let start: number | null = null
    const tick = (now: number) => {
      start ??= now
      const progress = Math.min(1, (now - start) / DURATION_MS)
      const eased = 1 - (1 - progress) ** 3
      setShown((value * BigInt(Math.round(eased * 1000))) / 1000n)
      if (progress < 1) frame = requestAnimationFrame(tick)
      else played.add(owner)
    }
    frame = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frame)
  }, [value, owner])

  // Screen readers get the final value, not every step.
  return <><span aria-hidden="true">{format(shown)}</span><span className="sr-only">{format(value)}</span></>
}
