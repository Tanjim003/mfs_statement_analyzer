import axios from 'axios'
import { useEffect, useMemo, useRef, useState, type DragEvent, type FormEvent, type ReactNode } from 'react'
import {
  ArrowDownLeft,
  ArrowRight,
  ArrowUpRight,
  Banknote,
  Bus,
  ChartNoAxesCombined,
  ChevronDown,
  Clapperboard,
  CircleCheck,
  Clock3,
  Eye,
  EyeOff,
  FileText,
  GraduationCap,
  HeartPulse,
  Home,
  Info,
  ReceiptText,
  Send,
  ShieldCheck,
  ShoppingBag,
  ShoppingBasket,
  Smartphone,
  TriangleAlert,
  Upload,
  Utensils,
  Wallet,
  X,
} from 'lucide-react'
import './App.css'
import { AmountToggle } from './AmountToggle'
import { AmountsContext, useMoney } from './amounts'
import { CountUp } from './CountUp'
import { ErrorBoundary } from './ErrorBoundary'
import { matchesFilter, type Filter } from './filter'
import posthog from './posthog'
import { displayDate, toMinorUnits } from './format'
import type { AnalyzeResponse, StatementSummary, TransactionResponse } from './types'

type Screen = 'Home' | 'Upload' | 'Activity' | 'Insights'

type InsightsModule = typeof import('./Insights')

// App name shown in the header. Also update <title> in index.html.
const APP_NAME = 'Statement Analyzer'

const navigation: { label: Screen; icon: typeof Home }[] = [
  { label: 'Home', icon: Home },
  { label: 'Upload', icon: Upload },
  { label: 'Activity', icon: Clock3 },
  { label: 'Insights', icon: ChartNoAxesCombined },
]

// Development: always same origin (/api is forwarded by the Vite dev proxy), so the
// app works from a phone on the same Wi-Fi whatever is in the environment.
// Production build: set VITE_API_BASE_URL if the backend is on another domain.
const API_BASE_URL = import.meta.env.DEV
  ? ''
  : (import.meta.env.VITE_API_BASE_URL || '').replace(/\/+$/, '')
const MAX_UPLOAD_BYTES = 5 * 1024 * 1024
const SAFE_API_ERRORS = new Set([
  'The uploaded file is empty.',
  'The uploaded file is too large. The maximum size is 5 MB.',
  'The uploaded file is not a valid PDF.',
  'This PDF is password-protected. Please enter its password.',
  'The PDF password is incorrect.',
  'No readable text was found in this PDF. Scanned statements are not supported.',
  "We couldn't read the transactions in this statement. The format may not be supported yet.",
  'No transactions were found in this PDF. Please upload a bKash statement.',
  'The server is busy analyzing other statements. Please try again in a moment.',
])

// Icons for money going out. Anything not listed gets a plain arrow.
const CATEGORY_ICONS: Record<string, typeof Home> = {
  Food: Utensils,
  Groceries: ShoppingBasket,
  Transport: Bus,
  Healthcare: HeartPulse,
  Shopping: ShoppingBag,
  Mobile: Smartphone,
  Transfer: Send,
  'Cash Withdrawal': Banknote,
  Bills: ReceiptText,
  Education: GraduationCap,
  Entertainment: Clapperboard,
}

/** Group consecutive transactions that share a date, keeping statement order. */
function groupByDate(transactions: TransactionResponse[]) {
  const groups: { date: string; items: TransactionResponse[] }[] = []
  for (const transaction of transactions) {
    const last = groups.at(-1)
    if (last && last.date === transaction.date) {
      last.items.push(transaction)
    } else {
      groups.push({ date: transaction.date, items: [transaction] })
    }
  }
  return groups
}

// Errors that mean "you need the right password": the hint opens by itself.
const PASSWORD_ERRORS = new Set([
  'This PDF is password-protected. Please enter its password.',
  'The PDF password is incorrect.',
])

function getUploadError(error: unknown): string {
  if (axios.isAxiosError<{ detail?: unknown }>(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string' && SAFE_API_ERRORS.has(detail)) {
      return detail
    }

    if (!error.response) {
      return 'Could not reach the analysis server. Make sure the backend is running and try again.'
    }
  }

  return 'The statement could not be analyzed. Please check the PDF and try again.'
}

function App() {
  const [screen, setScreen] = useState<Screen>('Home')
  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null)
  const [justAnalyzed, setJustAnalyzed] = useState(false)
  const [resetKey, setResetKey] = useState(0)
  const [filter, setFilter] = useState<Filter>(null) // set on Home or Insights, used by Activity
  const [amountsHidden, setAmountsHidden] = useState(false)
  const amounts = useMemo(
    () => ({ hidden: amountsHidden, toggle: () => setAmountsHidden((hidden) => !hidden) }),
    [amountsHidden],
  )
  const transactions = analysis?.transactions ?? null

  // The filter is never sent to analytics: it says something about the statement.
  function goTo(next: Screen, nextFilter: Filter = null) {
    posthog.capture('screen_viewed', { screen: next, previous_screen: screen })
    setScreen(next)
    setFilter(nextFilter)
    setJustAnalyzed(false)
    window.scrollTo({ top: 0 })
  }

  function handleAnalyzed(result: AnalyzeResponse) {
    setAnalysis(result)
    goTo('Activity')
    setJustAnalyzed(true) // show the success banner on Activity
  }

  return (
    <AmountsContext value={amounts}>
    <div className="app-shell">
      <header className="topbar">
        <button className="brand" onClick={() => goTo('Home')} aria-label={`${APP_NAME} home`}>
          <span className="brand-mark"><Wallet size={18} strokeWidth={2.4} /></span>
          {APP_NAME}
        </button>
        <span className="privacy-pill"><ShieldCheck size={16} /> Private</span>
      </header>

      <main className="main-content">
        <ErrorBoundary key={`${screen}-${resetKey}`} onReset={() => setResetKey((k) => k + 1)}>
        {screen === 'Home' && (
          <HomeScreen
            transactions={transactions}
            summary={analysis?.summary ?? null}
            onUpload={() => goTo('Upload')}
            onActivity={(next) => goTo('Activity', next)}
            onInsights={() => goTo('Insights')}
          />
        )}
        {screen === 'Upload' && <UploadScreen onAnalyzed={handleAnalyzed} />}
        {screen === 'Activity' && (
          <ActivityScreen
            transactions={transactions}
            filter={filter}
            onFilter={setFilter}
            banner={justAnalyzed && analysis ? (
              <div className="success-banner" role="status">
                <CircleCheck size={22} />
                <span><b>Statement analyzed</b>{analysis.transactions.length} transactions found</span>
                <button onClick={() => goTo('Insights')}>See insights <ArrowRight size={16} /></button>
              </div>
            ) : null}
            onUpload={() => goTo('Upload')}
          />
        )}
        {screen === 'Insights' && (analysis
          ? <LazyInsights summary={analysis.summary} onCategory={(category) => goTo('Activity', { category })} />
          : <div className="page"><div className="page-title"><h1>Insights</h1></div><EmptyState text="Analyze a statement to see where your money goes, your top places and spending trends." onUpload={() => goTo('Upload')} /></div>)}
        </ErrorBoundary>
      </main>

      <nav className="bottom-nav" aria-label="Main navigation">
        {navigation.map(({ label, icon: Icon }) => (
          <button
            key={label}
            className={`nav-item ${screen === label ? 'active' : ''}`}
            onClick={() => goTo(label)}
            aria-current={screen === label ? 'page' : undefined}
          >
            <Icon size={22} strokeWidth={screen === label ? 2.3 : 1.9} />
            <span>{label}</span>
          </button>
        ))}
      </nav>
    </div>
    </AmountsContext>
  )
}

function HomeScreen({
  transactions,
  summary,
  onUpload,
  onActivity,
  onInsights,
}: {
  transactions: TransactionResponse[] | null
  summary: StatementSummary | null
  onUpload: () => void
  onActivity: (filter: Filter) => void
  onInsights: () => void
}) {
  const { hidden, formatMoney, money } = useMoney()

  if (!transactions || !summary) {
    return (
      <div className="page">
        <section className="hero-card">
          <span className="hero-icon"><FileText size={26} /></span>
          <h1>See where your money goes</h1>
          <p>Upload a bKash statement PDF and get a simple breakdown of what came in and what went out.</p>
          <button className="primary-button" onClick={onUpload}>
            Analyze a statement <ArrowRight size={18} />
          </button>
        </section>
        <ul className="trust-list">
          <li><ShieldCheck size={18} /> Processed in memory, never stored</li>
          <li><ShieldCheck size={18} /> Phone numbers and IDs are removed</li>
        </ul>
      </div>
    )
  }

  const recent = transactions.slice(0, 5)
  const net = toMinorUnits(summary.net)
  const topCategories = summary.spending_by_category.slice(0, 3)

  return (
    <div className="page">
      <section className="net-card" aria-label="Balance and net cash flow">
        <div className="net-top">
          <span className="net-label">{summary.closing_balance !== null ? 'Balance at end of statement' : 'Net for this statement'}</span>
          <AmountToggle />
        </div>
        <strong className="net-value">
          <CountUp value={summary.closing_balance !== null ? toMinorUnits(summary.closing_balance) : net} owner={summary} format={formatMoney} />
        </strong>
        <span className="net-meta">
          {summary.closing_balance !== null && <>Net {net > 0n && !hidden ? '+' : ''}{formatMoney(net)} · </>}{transactions.length} transactions
        </span>
      </section>

      <BalanceNotice transactions={transactions} onReview={() => onActivity('review')} />

      <section className="stat-row" aria-label="Money in and out">
        <button className="stat-card in" onClick={() => onActivity('in')}>
          <span className="stat-label"><ArrowDownLeft size={18} /> Money in</span>
          <strong>{money(summary.total_in)}</strong>
          <span className="stat-note">See payments</span>
        </button>
        <button className="stat-card out" onClick={() => onActivity('out')}>
          <span className="stat-label"><ArrowUpRight size={18} /> Money out</span>
          <strong>{money(summary.total_out)}</strong>
          <span className="stat-note">incl. fees</span>
        </button>
      </section>

      {topCategories.length > 0 && (
        <section className="where-card">
          <div className="section-heading">
            <h2>Where it went</h2>
            <button className="text-action" onClick={onInsights}>See insights <ArrowRight size={16} /></button>
          </div>
          {topCategories.map(({ category, share }) => (
            <button key={category} className="where-row" onClick={() => onActivity({ category })}>
              <span className="where-label"><span>{category}</span><span>{share > 0 && share < 1 ? '<1' : Math.round(share)}%</span></span>
              <span className="where-track"><span className="where-fill" style={{ width: `${Math.max(2, share)}%` }} /></span>
            </button>
          ))}
        </section>
      )}

      <section>
        <div className="section-heading">
          <h2>Recent</h2>
          <button className="text-action" onClick={() => onActivity(null)}>See all <ArrowRight size={16} /></button>
        </div>
        <ul className="txn-list">
          {recent.map((transaction, index) => (
            <TransactionRow key={index} transaction={transaction} showDate />
          ))}
        </ul>
      </section>

      <button className="primary-button" onClick={onUpload}>
        <Upload size={18} /> Analyze another statement
      </button>
    </div>
  )
}

/** Says whether the numbers we read add up with the balances printed on the statement. */
function BalanceNotice({ transactions, onReview }: { transactions: TransactionResponse[]; onReview: () => void }) {
  const wrong = transactions.filter((transaction) => transaction.balance_check === 'mismatch').length
  if (wrong > 0) {
    return (
      <div className="balance-notice warn">
        <TriangleAlert size={20} />
        <span>{wrong} {wrong === 1 ? "transaction doesn't" : "transactions don't"} add up with the statement's balance. We may have misread {wrong === 1 ? 'it' : 'them'}.</span>
        <button onClick={onReview}>Show</button>
      </div>
    )
  }
  const checked = transactions.some((transaction) => transaction.balance_check === 'ok')
  return (
    <p className="balance-notice">
      {checked ? <CircleCheck size={18} /> : <Info size={18} />}
      {checked ? "Adds up with the statement's balance" : "Couldn't be checked against the statement's balance"}
    </p>
  )
}

function TransactionRow({ transaction, showDate = false }: { transaction: TransactionResponse; showDate?: boolean }) {
  const [open, setOpen] = useState(false)
  const { hidden, formatMoney, money } = useMoney()
  const amount = toMinorUnits(transaction.amount)
  const isIncome = amount > 0n
  const Icon = isIncome ? ArrowDownLeft : CATEGORY_ICONS[transaction.category] ?? ArrowUpRight
  const title = transaction.description || transaction.transaction_type
  const sign = hidden ? '' : isIncome ? '+' : amount < 0n ? '−' : ''

  return (
    <li className="txn">
      <button className="txn-row" onClick={() => setOpen((shown) => !shown)} aria-expanded={open}>
        <span className={`txn-icon ${isIncome ? 'in' : 'out'}`} aria-hidden="true"><Icon size={18} /></span>
        <span className="txn-main">
          <span className={`txn-title ${open ? 'open' : ''}`}>{title}</span>
          <span className="txn-meta">{showDate ? displayDate(transaction.date) : transaction.time} · {transaction.category}</span>
          {transaction.balance_check === 'mismatch' && <span className="txn-flag"><TriangleAlert size={13} /> Check this one</span>}
        </span>
        <span className={`txn-amount ${isIncome ? 'in' : ''}`}>{sign}{formatMoney(amount < 0n ? -amount : amount)}</span>
        <ChevronDown className="txn-chevron" size={16} aria-hidden="true" />
      </button>
      {open && (
        <dl className="txn-details">
          <dt>Type</dt><dd>{transaction.transaction_type}</dd>
          <dt>When</dt><dd>{displayDate(transaction.date)}, {transaction.time}</dd>
          <dt>Fee</dt><dd>{money(transaction.fee)}</dd>
          {transaction.balance !== null && <><dt>Balance after</dt><dd>{money(transaction.balance)}</dd></>}
        </dl>
      )}
    </li>
  )
}

function UploadScreen({ onAnalyzed }: { onAnalyzed: (result: AnalyzeResponse) => void }) {
  const fileInput = useRef<HTMLInputElement>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [showPasswordHint, setShowPasswordHint] = useState(false)
  const [isDragging, setIsDragging] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function selectFile(file: File | undefined) {
    if (!file) return
    setSelectedFile(file)
    setError(null)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!selectedFile) return

    if (!selectedFile.name.toLowerCase().endsWith('.pdf')) {
      setError('Please choose a PDF file.')
      posthog.capture('statement_analysis_failed', { reason: 'not_a_pdf', has_password: password !== '' })
      return
    }
    if (selectedFile.size > MAX_UPLOAD_BYTES) {
      setError('The uploaded file is too large. The maximum size is 5 MB.')
      posthog.logger.warn('statement upload rejected: file too large', { file_size_bytes: selectedFile.size, max_bytes: MAX_UPLOAD_BYTES })
      posthog.capture('statement_analysis_failed', { reason: 'file_too_large', has_password: password !== '', file_size_bytes: selectedFile.size })
      return
    }

    setError(null)
    setIsSubmitting(true)
    const formData = new FormData()
    formData.append('file', selectedFile, 'statement.pdf')
    if (password !== '') {
      formData.append('password', password)
    }

    let result: AnalyzeResponse | null = null
    try {
      const response = await axios.post<AnalyzeResponse>(
        `${API_BASE_URL}/api/v1/statements/analyze`,
        formData,
      )
      result = response.data
      posthog.capture('statement_analyzed', {
        transaction_count: result.transactions.length,
        has_password: password !== '',
        file_size_bytes: selectedFile.size,
      })
      posthog.logger.info('statement analysis completed', {
        transaction_count: result.transactions.length,
        has_password: password !== '',
        file_size_bytes: selectedFile.size,
      })
    } catch (requestError: unknown) {
      const message = getUploadError(requestError)
      setError(message)
      posthog.capture('statement_analysis_failed', {
        reason: 'request_failed',
        error_message: message,
        has_password: password !== '',
        http_status: axios.isAxiosError(requestError) ? requestError.response?.status ?? null : null,
      })
      posthog.logger.error('statement analysis request failed', {
        error_message: message,
        has_password: password !== '',
        http_status: axios.isAxiosError(requestError) ? requestError.response?.status ?? null : null,
      })
      if (PASSWORD_ERRORS.has(message)) {
        setShowPasswordHint(true)
      }
    } finally {
      setIsSubmitting(false)
      setSelectedFile(null)
      setPassword('')
      if (fileInput.current) {
        fileInput.current.value = ''
      }
    }

    if (result) {
      onAnalyzed(result)
    }
  }

  function handleDrop(event: DragEvent<HTMLButtonElement>) {
    event.preventDefault()
    setIsDragging(false)
    selectFile(event.dataTransfer.files[0])
  }

  return (
    <div className="page">
      <div className="page-title">
        <h1>Analyze a statement</h1>
        <p>Choose your bKash statement PDF (max 5 MB).</p>
      </div>
      <form className="card upload-form" onSubmit={handleSubmit}>
        <input
          ref={fileInput}
          className="file-input"
          type="file"
          accept=".pdf,application/pdf"
          aria-label="Choose a bKash statement PDF"
          onChange={(event) => {
            selectFile(event.currentTarget.files?.[0])
            event.currentTarget.value = ''
          }}
        />
        <button
          className={`dropzone ${isDragging ? 'dragging' : ''} ${selectedFile ? 'selected' : ''}`}
          type="button"
          onClick={() => fileInput.current?.click()}
          onDragOver={(event) => {
            event.preventDefault()
            setIsDragging(true)
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          disabled={isSubmitting}
        >
          <span className={`drop-icon ${isSubmitting ? 'reading' : ''}`}>{selectedFile ? <FileText size={24} /> : <Upload size={24} />}</span>
          <strong role="status">{isSubmitting ? 'Reading your statement…' : selectedFile ? 'PDF selected' : 'Tap to choose a PDF'}</strong>
          <span>{isSubmitting ? 'Keep this page open' : selectedFile ? 'Tap to choose a different file' : 'or drag it here'}</span>
          {isSubmitting && <span className="progress" aria-hidden="true"><span /></span>}
        </button>

        <div className="field">
          <span className="field-label-row">
            <label htmlFor="pdf-password">PDF password <em>(if it has one)</em></label>
            <button
              type="button"
              className="hint-button"
              onClick={() => setShowPasswordHint((shown) => !shown)}
              aria-expanded={showPasswordHint}
              aria-controls="password-hint"
            >
              <Info size={16} /> Which password?
            </button>
          </span>
          {showPasswordHint && (
            <div id="password-hint" className="hint-bubble" role="note">
              <p>
                bKash locks your statement PDF with a password. It's your <strong>bKash account
                number</strong>: the phone number you opened the account with, like <strong>01XXXXXXXXX</strong>.
              </p>
              <p className="hint-bubble-note">It's only used to open the file. It isn't stored.</p>
            </div>
          )}
          <span className="password-input">
            <input
              id="pdf-password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="off"
              autoCapitalize="off"
              autoCorrect="off"
              spellCheck={false}
              enterKeyHint="go"
              value={password}
              onChange={(event) => setPassword(event.currentTarget.value)}
              disabled={isSubmitting}
            />
            <button
              type="button"
              className="reveal-button"
              onClick={() => setShowPassword((shown) => !shown)}
              aria-label={showPassword ? 'Hide password' : 'Show password'}
            >
              {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
            </button>
          </span>
        </div>

        {error && <p className="error-box" role="alert">{error}</p>}

        <button className="primary-button" type="submit" disabled={!selectedFile || isSubmitting}>
          {isSubmitting ? 'Analyzing…' : 'Analyze statement'}
        </button>
        <p className="fine-print"><ShieldCheck size={16} /> The file and password are only used for this request and are not stored.</p>
      </form>
    </div>
  )
}

function ActivityScreen({ transactions, filter, onFilter, banner, onUpload }: {
  transactions: TransactionResponse[] | null
  filter: Filter
  onFilter: (filter: Filter) => void
  banner: ReactNode
  onUpload: () => void
}) {
  if (!transactions?.length) {
    return (
      <div className="page">
        <div className="page-title"><h1>Activity</h1></div>
        <EmptyState text="No statement analyzed yet." onUpload={onUpload} />
      </div>
    )
  }

  const shown = transactions.filter((transaction) => matchesFilter(transaction, filter))
  const category = filter !== null && typeof filter === 'object' ? filter.category : null
  const chips: { label: string; value: Filter }[] = [
    { label: 'All', value: null },
    { label: 'Money in', value: 'in' },
    { label: 'Money out', value: 'out' },
  ]

  return (
    <div className="page">
      {banner}
      <div className="title-row">
        <div className="page-title">
          <h1>Activity</h1>
          <p role="status">{filter === null ? '' : `${shown.length} of `}{transactions.length} transactions</p>
        </div>
        <AmountToggle />
      </div>
      {filter !== 'review' && <BalanceNotice transactions={transactions} onReview={() => onFilter('review')} />}
      <div className="chips" role="group" aria-label="Filter transactions">
        {chips.map(({ label, value }) => (
          <button key={label} className="chip" aria-pressed={filter === value} onClick={() => onFilter(value)}>{label}</button>
        ))}
        {filter === 'review' && (
          <button className="chip" aria-pressed="true" aria-label="To check, clear filter" onClick={() => onFilter(null)}>To check <X size={16} /></button>
        )}
        {category && (
          <button className="chip" aria-pressed="true" aria-label={`${category}, clear filter`} onClick={() => onFilter(null)}>{category} <X size={16} /></button>
        )}
      </div>
      {/* The key restarts the list for each filter, so no row stays open by accident. */}
      <div className="date-groups" key={category ?? String(filter)}>
        {shown.length === 0 && <p className="loading">No transactions to show here.</p>}
        {groupByDate(shown).map((group, groupIndex) => (
          <section key={groupIndex} className="date-group">
            <h2 className="date-heading">{displayDate(group.date)}</h2>
            <ul className="txn-list">
              {group.items.map((transaction, index) => (
                <TransactionRow key={index} transaction={transaction} />
              ))}
            </ul>
          </section>
        ))}
      </div>
    </div>
  )
}

/**
 * Loads the Insights screen (and its chart library) on first visit, keeping it
 * out of the initial download. If loading fails (flaky mobile network, or the
 * dev server re-bundling) we show a retry button instead of a blank page.
 */
function LazyInsights({ summary, onCategory }: { summary: StatementSummary; onCategory: (category: string) => void }) {
  const [module, setModule] = useState<InsightsModule | null>(null)
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    import('./Insights')
      .then((loaded) => { if (active) setModule(loaded) })
      .catch(() => { if (active) setFailed(true) })
    return () => { active = false }
  }, [attempt])

  if (module) return <module.InsightsScreen summary={summary} onCategory={onCategory} />
  if (failed) {
    return (
      <div className="card empty-card" role="alert">
        <h2>Couldn't load insights</h2>
        <p>Check your connection and try again. Your statement is still here.</p>
        <button className="primary-button" onClick={() => { setFailed(false); setAttempt((n) => n + 1) }}>Try again</button>
      </div>
    )
  }
  return <p className="loading">Loading insights…</p>
}

function EmptyState({ text, onUpload }: { text: string; onUpload: () => void }) {
  return (
    <div className="card empty-card">
      <p>{text}</p>
      <button className="primary-button" onClick={onUpload}>Analyze a statement <ArrowRight size={18} /></button>
    </div>
  )
}

export default App
