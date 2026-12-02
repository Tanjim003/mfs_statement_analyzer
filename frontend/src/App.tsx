import { useState, type ReactNode } from 'react'
import {
  ArrowDownLeft,
  ArrowRight,
  ArrowUpRight,
  Bell,
  ChartNoAxesCombined,
  ChevronRight,
  CircleHelp,
  Clock3,
  FileText,
  Home,
  Plus,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  Upload,
  Wallet,
} from 'lucide-react'
import './App.css'

type Screen = 'Home' | 'Upload' | 'Activity' | 'Insights' | 'Settings'

const navigation: { label: Screen; icon: typeof Home }[] = [
  { label: 'Home', icon: Home },
  { label: 'Upload', icon: Upload },
  { label: 'Activity', icon: Clock3 },
  { label: 'Insights', icon: ChartNoAxesCombined },
  { label: 'Settings', icon: Settings },
]

const transactions = [
  { name: 'Grocery & essentials', detail: 'bKash · Today, 10:42 AM', amount: '৳ 2,450', icon: 'G', tone: 'mint', kind: 'out' },
  { name: 'Salary received', detail: 'Bank transfer · Yesterday', amount: '৳ 42,000', icon: '↙', tone: 'green', kind: 'in' },
  { name: 'Ride share', detail: 'Nagad · 24 May, 8:16 PM', amount: '৳ 380', icon: 'R', tone: 'peach', kind: 'out' },
]

function App() {
  const [screen, setScreen] = useState<Screen>('Home')

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#home" onClick={() => setScreen('Home')} aria-label="Ledgerly home">
          <span className="brand-mark"><Wallet size={19} strokeWidth={2.4} /></span>
          <span>ledgerly<span className="brand-period">.</span></span>
        </a>
        <div className="topbar-actions">
          <span className="privacy-pill"><ShieldCheck size={14} /> Private by design</span>
          <button className="icon-button notification-button" aria-label="Notifications"><Bell size={19} /><i /></button>
          <button className="avatar" aria-label="Your profile">T</button>
        </div>
      </header>

      <main className="main-content">
        {screen === 'Home' && <HomeScreen onUpload={() => setScreen('Upload')} onActivity={() => setScreen('Activity')} />}
        {screen === 'Upload' && <UploadScreen />}
        {screen === 'Activity' && <ActivityScreen />}
        {screen === 'Insights' && <PlaceholderScreen title="Your insights" description="A clearer picture of your money is on its way." icon={<ChartNoAxesCombined size={23} />} />}
        {screen === 'Settings' && <PlaceholderScreen title="Your preferences" description="Manage providers, privacy and app preferences here." icon={<Settings size={23} />} />}
      </main>

      <nav className="bottom-nav" aria-label="Main navigation">
        {navigation.map(({ label, icon: Icon }) => (
          <button key={label} className={`nav-item ${screen === label ? 'active' : ''}`} onClick={() => setScreen(label)} aria-current={screen === label ? 'page' : undefined}>
            <Icon size={20} strokeWidth={screen === label ? 2.25 : 1.8} />
            <span>{label}</span>
          </button>
        ))}
      </nav>
    </div>
  )
}

function HomeScreen({ onUpload, onActivity }: { onUpload: () => void; onActivity: () => void }) {
  return (
    <div className="page home-page">
      <section className="welcome-row">
        <div><p className="eyebrow">MONDAY, 26 MAY 2025</p><h1>Good morning, Tonmoy <span className="wave">✳</span></h1><p className="welcome-copy">Here’s how your money is moving.</p></div>
        <button className="period-select">This month <ChevronRight size={15} /></button>
      </section>

      <section className="summary-grid" aria-label="Monthly financial overview">
        <article className="balance-card">
          <div className="balance-card-top"><span className="card-label">NET CASH FLOW</span><span className="balance-icon"><Wallet size={17} /></span></div>
          <div className="balance-value">৳ 28,420<span>.00</span></div>
          <div className="balance-foot"><span className="trend-chip"><ArrowUpRight size={14} /> 12.8%</span><span>vs. last month</span><span className="sparkline" aria-hidden="true"><i/><i/><i/><i/><i/><i/><i/><i/><i/></span></div>
        </article>
        <article className="stat-card inflow-card"><div className="stat-heading"><span className="stat-icon inflow-icon"><ArrowDownLeft size={17} /></span><span className="card-label">TOTAL INFLOW</span></div><strong>৳ 52,800</strong><span className="stat-note">Across 2 providers</span></article>
        <article className="stat-card outflow-card"><div className="stat-heading"><span className="stat-icon outflow-icon"><ArrowUpRight size={17} /></span><span className="card-label">TOTAL OUTFLOW</span></div><strong>৳ 24,380</strong><span className="stat-note">Across 36 transactions</span></article>
      </section>

      <section className="content-grid">
        <div className="primary-column">
          <div className="section-heading"><div><p className="eyebrow">YOUR MONEY, AT A GLANCE</p><h2>Recent activity</h2></div><button className="text-action" onClick={onActivity}>See all <ArrowRight size={15} /></button></div>
          <div className="activity-card">
            {transactions.map((transaction, index) => <TransactionRow key={transaction.name} transaction={transaction} last={index === transactions.length - 1} />)}
          </div>
        </div>
        <aside className="side-column">
          <div className="upload-card"><div className="upload-illustration"><span className="upload-orbit orbit-one"/><span className="upload-orbit orbit-two"/><FileText size={27} /></div><p className="eyebrow">READY WHEN YOU ARE</p><h3>Make sense of your statement</h3><p className="upload-copy">Upload a PDF and get a clear view of where your money goes.</p><button className="primary-button" onClick={onUpload}><Plus size={17} /> Analyze a statement <ArrowRight size={16} /></button><div className="upload-trust"><ShieldCheck size={14} /> Your file is never stored</div></div>
          <div className="analysis-card"><div className="analysis-icon"><Sparkles size={17} /></div><div><span className="card-label">LATEST ANALYSIS</span><strong>May statement</strong><span className="analysis-meta">Analyzed 2 days ago · 42 transactions</span></div><ChevronRight className="analysis-chevron" size={18} /></div>
        </aside>
      </section>
      <footer className="page-footer"><span><ShieldCheck size={14} /> Your finances stay yours.</span><span>Supports bKash, Nagad & more <span className="footer-dot">·</span> <button onClick={() => {}}>How it works <ArrowRight size={12} /></button></span></footer>
    </div>
  )
}

function TransactionRow({ transaction, last }: { transaction: (typeof transactions)[number]; last: boolean }) {
  return <div className={`transaction-row ${last ? 'last' : ''}`}><span className={`merchant-icon ${transaction.tone}`}>{transaction.icon}</span><div className="transaction-info"><strong>{transaction.name}</strong><span>{transaction.detail}</span></div><div className="transaction-amount"><strong className={transaction.kind === 'in' ? 'positive' : ''}>{transaction.kind === 'in' ? '+' : '−'}{transaction.amount}</strong><span>{transaction.kind === 'in' ? 'Income' : 'Expense'}</span></div></div>
}

function UploadScreen() {
  return <div className="page secondary-page"><div className="page-title"><p className="eyebrow">PRIVATE, SIMPLE, SECURE</p><h1>Analyze a statement</h1><p>Choose your provider and upload a statement PDF to get started.</p></div><div className="upload-flow-card"><div className="step-label"><span>01</span> Select your provider</div><div className="provider-options"><button className="provider-option selected"><span className="provider-logo bkash">b</span><span>bKash</span><span className="radio-dot" /></button><button className="provider-option"><span className="provider-logo nagad">N</span><span>Nagad</span><span className="radio-dot" /></button><button className="provider-option"><span className="provider-logo bank">B</span><span>Bank PDF</span><span className="radio-dot" /></button></div><div className="step-label upload-step"><span>02</span> Add your statement</div><button className="dropzone"><span className="drop-icon"><Upload size={21} /></span><strong>Tap to choose a PDF</strong><span>or drop it here · Maximum file size 20 MB</span></button><div className="secure-note"><ShieldCheck size={15} /> Your statement is analyzed in memory and never stored.</div></div></div>
}

function ActivityScreen() {
  return <div className="page secondary-page"><div className="page-title"><p className="eyebrow">YOUR MONEY, AT A GLANCE</p><h1>Activity</h1><p>Transactions from your latest statement analysis.</p></div><div className="activity-toolbar"><div className="search-field"><Search size={17} /><span>Search transactions</span></div><button className="filter-button">All activity <ChevronRight size={15} /></button></div><div className="activity-card full-activity">{transactions.map((transaction, index) => <TransactionRow key={transaction.name} transaction={transaction} last={index === transactions.length - 1} />)}</div></div>
}

function PlaceholderScreen({ title, description, icon }: { title: string; description: string; icon: ReactNode }) {
  return <div className="page secondary-page"><div className="page-title"><p className="eyebrow">LEDGERLY</p><h1>{title}</h1><p>{description}</p></div><div className="coming-card"><span className="coming-icon">{icon}</span><h2>A little more clarity, soon.</h2><p>This space will fill in as you analyze your statements.</p><div className="coming-badge"><CircleHelp size={14} /> Your data stays on this device</div></div></div>
}

export default App
