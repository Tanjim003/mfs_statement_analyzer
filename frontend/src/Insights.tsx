import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { CalendarDays, Receipt, Store, Tag, TrendingUp } from 'lucide-react'
import { AmountToggle } from './AmountToggle'
import { useMoney } from './amounts'
import type { StatementSummary } from './types'
import {
  displayDate,
  formatLongDate,
  formatMonth,
  formatShortDate,
  formatWeekdayDate,
  toMinorUnits,
} from './format'

// Validated with the dataviz palette checker against the white card surface.
const CHART_COLOR = '#7f77dd'
const MAX_DAILY_BARS = 62 // longer statements switch to monthly bars

export function InsightsScreen({ summary, onCategory }: { summary: StatementSummary; onCategory: (category: string) => void }) {
  const { money, moneyWhole } = useMoney()
  const spentAnything = toMinorUnits(summary.total_out) > 0n
  const topCategory = summary.spending_by_category[0]
  const topMerchant = summary.top_merchants[0]
  const biggestDay = summary.biggest_spending_day
  const busiestWeekday = [...summary.by_weekday].sort((a, b) => Number(b.money_out) - Number(a.money_out))[0]

  return (
    <div className="page">
      <div className="page-title">
        <h1>Insights</h1>
        {summary.period_start && summary.period_end && (
          <p>{formatLongDate(summary.period_start)} – {formatLongDate(summary.period_end)} · {summary.days} days</p>
        )}
      </div>

      <section className="spend-hero" aria-label="Total spent">
        <div className="net-top"><span className="net-label">You spent</span><AmountToggle /></div>
        <strong className="net-value">{moneyWhole(summary.total_out)}</strong>
        <div className="spend-hero-stats">
          <div><span>Per day</span><strong>{moneyWhole(summary.average_daily_spend)}</strong></div>
          <div><span>Fees paid</span><strong>{money(summary.total_fees)}</strong></div>
          <div><span>Money in</span><strong>{moneyWhole(summary.total_in)}</strong></div>
        </div>
      </section>

      {spentAnything && (
        <ul className="highlights" aria-label="Highlights">
          {topCategory && (
            <li><Tag size={20} /><span>Most spending went to <b>{topCategory.category}</b> — {Math.round(topCategory.share)}% ({moneyWhole(topCategory.amount)})</span></li>
          )}
          {topMerchant && (
            <li><Store size={20} /><span>Top place: <b>{topMerchant.name}</b>, {moneyWhole(topMerchant.amount)} over {topMerchant.count} {topMerchant.count === 1 ? 'payment' : 'payments'}</span></li>
          )}
          {biggestDay && (
            <li><CalendarDays size={20} /><span>Biggest day: <b>{formatWeekdayDate(biggestDay.date)}</b> — {moneyWhole(biggestDay.money_out)}</span></li>
          )}
          {busiestWeekday && Number(busiestWeekday.money_out) > 0 && (
            <li><TrendingUp size={20} /><span>You spend the most on <b>{busiestWeekday.weekday}days</b></span></li>
          )}
        </ul>
      )}

      <TrendCard summary={summary} />
      <CategoryCard summary={summary} onCategory={onCategory} />

      {summary.top_merchants.length > 0 && (
        <section className="card insight-card">
          <h2>Where you spend most</h2>
          <ol className="rank-list">
            {summary.top_merchants.map((merchant, index) => (
              <li key={merchant.name}>
                <span className="rank">{index + 1}</span>
                <span className="rank-main"><span className="rank-title">{merchant.name}</span><span className="rank-meta">{merchant.count} {merchant.count === 1 ? 'payment' : 'payments'}</span></span>
                <span className="rank-value">{money(merchant.amount)}</span>
              </li>
            ))}
          </ol>
        </section>
      )}

      {summary.top_expenses.length > 0 && (
        <section className="card insight-card">
          <h2>Biggest expenses</h2>
          <ol className="rank-list">
            {summary.top_expenses.map((expense, index) => (
              <li key={index}>
                <span className="rank"><Receipt size={16} /></span>
                <span className="rank-main"><span className="rank-title">{expense.title}</span><span className="rank-meta">{displayDate(expense.date)} · {expense.category}</span></span>
                <span className="rank-value">{money(expense.amount)}</span>
              </li>
            ))}
          </ol>
        </section>
      )}

      <WeekdayCard summary={summary} />
    </div>
  )
}

function TrendCard({ summary }: { summary: StatementSummary }) {
  const { money, moneyCompact } = useMoney()
  const monthly = summary.daily.length > MAX_DAILY_BARS
  const data = monthly
    ? summary.monthly.map((m) => ({ label: formatMonth(m.month), out: Number(m.money_out), raw: m.money_out }))
    : summary.daily.map((d) => ({ label: formatShortDate(d.date), out: Number(d.money_out), raw: d.money_out }))

  if (data.length === 0) return null

  return (
    <section className="card insight-card">
      <h2>Spending {monthly ? 'by month' : 'by day'}</h2>
      <p className="card-sub">Tap a bar to see the amount</p>
      <div className="chart" role="img" aria-label={`Bar chart of money spent ${monthly ? 'per month' : 'per day'}`}>
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={data} margin={{ top: 8, right: 4, bottom: 0, left: 0 }} barCategoryGap={2}>
            <CartesianGrid vertical={false} stroke="#efeff3" />
            <XAxis dataKey="label" tickLine={false} axisLine={{ stroke: '#e2e2e8' }} tick={{ fontSize: 12, fill: '#5e5e66' }} interval="preserveStartEnd" minTickGap={24} />
            <YAxis width={48} tickLine={false} axisLine={false} tick={{ fontSize: 12, fill: '#5e5e66' }} tickFormatter={moneyCompact} />
            <Tooltip
              cursor={{ fill: '#eeedfe' }}
              content={({ active, payload }) => {
                const point = payload?.[0]?.payload as (typeof data)[number] | undefined
                if (!active || !point) return null
                return <div className="chart-tip"><span>{point.label}</span><strong>{money(point.raw)}</strong></div>
              }}
            />
            <Bar dataKey="out" name="Spent" fill={CHART_COLOR} radius={[4, 4, 0, 0]} maxBarSize={18} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <details className="table-toggle">
        <summary>Show as table</summary>
        <table>
          <thead><tr><th>{monthly ? 'Month' : 'Day'}</th><th>Spent</th></tr></thead>
          <tbody>{data.map((row) => <tr key={row.label}><td>{row.label}</td><td>{money(row.raw)}</td></tr>)}</tbody>
        </table>
      </details>
    </section>
  )
}

function CategoryCard({ summary, onCategory }: { summary: StatementSummary; onCategory: (category: string) => void }) {
  const { money } = useMoney()
  const categories = summary.spending_by_category
  if (categories.length === 0) return null
  const max = Math.max(...categories.map((c) => Number(c.amount)))

  return (
    <section className="card insight-card">
      <h2>Spending by category</h2>
      <p className="card-sub">Tap a category to see its payments</p>
      <ul className="bar-list">
        {categories.map((category) => (
          <li key={category.category}>
            <button className="bar-row" onClick={() => onCategory(category.category)}>
              <span className="bar-label">
                <span>{category.category}</span>
                <span><b>{money(category.amount)}</b> · {category.share > 0 && category.share < 1 ? '<1' : Math.round(category.share)}%</span>
              </span>
              <span className="bar-track"><span className="bar-fill" style={{ width: `${Math.max(2, (Number(category.amount) / max) * 100)}%` }} /></span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}

function WeekdayCard({ summary }: { summary: StatementSummary }) {
  const { money } = useMoney()
  const [selected, setSelected] = useState<string | null>(null)
  const values = summary.by_weekday.map((w) => Number(w.money_out))
  const max = Math.max(...values)
  if (max <= 0) return null
  const shown = summary.by_weekday.find((w) => w.weekday === selected)

  return (
    <section className="card insight-card">
      <h2>Spending by weekday</h2>
      <p className="card-sub">{shown ? <>{shown.weekday}: <b>{money(shown.money_out)}</b></> : 'Tap a day to see the amount'}</p>
      <div className="week-bars">
        {summary.by_weekday.map((w) => (
          <button
            key={w.weekday}
            className={`week-bar ${selected === w.weekday ? 'selected' : ''}`}
            onClick={() => setSelected(selected === w.weekday ? null : w.weekday)}
            aria-label={`${w.weekday}: ${money(w.money_out)}`}
          >
            <span className="week-bar-area"><span className="week-bar-fill" style={{ height: `${Math.max(2, (Number(w.money_out) / max) * 100)}%` }} /></span>
            <span className="week-bar-label">{w.weekday}</span>
          </button>
        ))}
      </div>
    </section>
  )
}
