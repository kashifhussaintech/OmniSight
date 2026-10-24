import { useEffect, useState } from 'react'
import {
  Activity,
  LayoutDashboard,
  Play,
  ShieldCheck,
  History,
  Settings,
  Bot,
  CheckCircle2,
  AlertTriangle,
  Loader2,
  Server,
} from 'lucide-react'

const navigation = [
  { name: 'Overview', icon: LayoutDashboard },
  { name: 'Test Runner', icon: Play },
  { name: 'Self-Healing', icon: ShieldCheck },
  { name: 'Run History', icon: History },
  { name: 'Settings', icon: Settings },
]

const emptyMetrics = {
  total: 0, passed: 0, failed: 0, errors: 0,
  confirmed_repairs: 0, unknown_repairs: 0, pass_rate: 0,
  average_duration: 0,
}

function App() {
  const [activePage, setActivePage] = useState('Overview')

  const [isRunning, setIsRunning] = useState(false)
  const [testResult, setTestResult] = useState(null)
  const [testError, setTestError] = useState('')
  const [backendStatus, setBackendStatus] = useState('checking')
  const [metrics, setMetrics] = useState(emptyMetrics)
  const [history, setHistory] = useState([])
  const [historyError, setHistoryError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    let active = true
    const refresh = async () => {
      try {
        const [m, h] = await Promise.all([
          fetch('/api/history/metrics'), fetch('/api/history/runs'),
        ])
        if (!m.ok || !h.ok) throw new Error('History API unavailable')
        const [metricData, historyData] = await Promise.all([m.json(), h.json()])
        if (active) {
          setMetrics(metricData)
          setHistory(historyData)
          setHistoryError('')
        }
      } catch (error) {
        if (active) setHistoryError(error.message || 'History unavailable')
      }
    }
    refresh()
    const interval = setInterval(refresh, 10000)
    return () => { active = false; clearInterval(interval) }
  }, [refreshKey])

  const liveMetrics = [
    { label: 'Total Tests', value: metrics.total, icon: Activity },
    { label: 'Passed', value: metrics.passed, icon: CheckCircle2 },
    { label: 'Confirmed Repairs', value: metrics.confirmed_repairs, icon: ShieldCheck },
    { label: 'Failed / Errors', value: metrics.failed + metrics.errors, icon: AlertTriangle },
  ]

  useEffect(() => {
    const controller = new AbortController()

    const checkBackend = async () => {
      try {
        const response = await fetch('/api/health', {
          signal: controller.signal,
        })

        if (!response.ok) {
          throw new Error('Backend unavailable')
        }

        const data = await response.json()

        setBackendStatus(
          data.status === 'healthy' ? 'connected' : 'disconnected'
        )
      } catch (error) {
        if (error.name !== 'AbortError') {
          setBackendStatus('disconnected')
        }
      }
    }

    checkBackend()

    return () => controller.abort()
  }, [])

  const runTest = async () => {
    if (isRunning) return

    setIsRunning(true)
    setTestResult(null)
    setTestError('')

    try {
      const response = await fetch('/api/tests/run', {
        method: 'POST',
      })

      if (!response.ok) {
        throw new Error(
          `Test execution failed (HTTP ${response.status})`
        )
      }

      const result = await response.json()

      if (!result || typeof result !== 'object') {
        throw new Error('Invalid response from backend')
      }

      setTestResult(result)
      setBackendStatus('connected')
      setRefreshKey((key) => key + 1)
    } catch (error) {
      setTestError(error.message || 'An unexpected error occurred')
      setBackendStatus('disconnected')
    } finally {
      setIsRunning(false)
    }
  }

  const testPassed = testResult?.status === 'passed'

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100">

      {/* Sidebar */}

      <aside className="flex w-64 flex-col border-r border-slate-800 bg-slate-900 p-6">
        <div className="mb-12 flex items-center gap-3">
          <div className="rounded-xl bg-indigo-600 p-2">
            <Bot size={26} />
          </div>

          <div>
            <h1 className="text-xl font-bold">OmniSight</h1>
            <p className="text-xs text-slate-400">
              AI Testing Platform
            </p>
          </div>
        </div>

        <nav className="space-y-2">
          {navigation.map(({ name, icon: Icon }) => (
            <button
              key={name}
              onClick={() => setActivePage(name)}
              className={`flex w-full items-center gap-3 rounded-lg px-4 py-3 text-left transition ${
                activePage === name
                  ? 'bg-indigo-600 text-white'
                  : 'text-slate-400 hover:bg-slate-800 hover:text-white'
              }`}
            >
              <Icon size={19} />
              {name}
            </button>
          ))}
        </nav>

        <div className="mt-auto border-t border-slate-800 pt-5">
          <p className="text-xs text-slate-500">
            OmniSight v0.1.0
          </p>

          <p className="mt-1 text-xs text-slate-400">
            Multimodal UI Self-Healing
          </p>
        </div>
      </aside>

      {/* Main Dashboard */}

      <main className="flex-1 p-8">

        {/* Header */}

        <header className="mb-10 flex items-center justify-between">
          <div>
            <p className="mb-2 text-sm text-indigo-400">
              AI-Powered Test Automation
            </p>

            <h2 className="text-3xl font-bold">
              {activePage}
            </h2>

            <p className="mt-2 text-slate-400">
              Monitor, execute, and analyze automated UI tests.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <span
              className={`rounded-full border px-4 py-2 text-sm ${
                backendStatus === 'connected'
                  ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-400'
                  : backendStatus === 'checking'
                    ? 'border-amber-500/30 bg-amber-500/10 text-amber-300'
                    : 'border-red-500/30 bg-red-500/10 text-red-400'
              }`}
            >
              {backendStatus === 'connected'
                ? 'Backend Connected'
                : backendStatus === 'checking'
                  ? 'Checking Backend'
                  : 'Backend Offline'}
            </span>

            <span className="rounded-full border border-amber-500/30 bg-amber-500/10 px-4 py-2 text-sm text-amber-300">
              Demo Mode
            </span>
          </div>
        </header>

        {/* Demo Metrics */}

        <section className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-4">
          {liveMetrics.map(({ label, value, icon: Icon }) => (
            <div
              key={label}
              className="rounded-2xl border border-slate-800 bg-slate-900 p-6"
            >
              <div className="mb-5 flex items-center justify-between">
                <span className="text-sm text-slate-400">
                  {label}
                </span>

                <Icon
                  className="text-indigo-400"
                  size={21}
                />
              </div>

              <p className="text-4xl font-bold">
                {value}
              </p>

              <p className="mt-3 text-xs text-slate-500">
                Recorded executions from SQLite
              </p>
            </div>
          ))}
        </section>

        {historyError && (
          <p role="alert" className="mt-5 text-sm text-amber-400">
            History unavailable: {historyError}
          </p>
        )}

        {activePage === 'Run History' && (
          <section className="mt-8 rounded-2xl border border-slate-800 bg-slate-900 p-6">
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
              <h3 className="text-xl font-semibold">Recent Test Executions</h3>
              <span className="text-sm text-slate-400">
                Pass rate: {metrics.pass_rate}% · Avg: {metrics.average_duration}s
              </span>
            </div>
            <p className="mb-4 text-xs text-slate-400">
              Confirmed repairs: {metrics.confirmed_repairs}. Repair status unknown for {metrics.unknown_repairs} run(s).
            </p>
            {history.length === 0 ? (
              <p className="text-slate-400">No recorded test runs yet. Run a test to begin.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead><tr className="border-b border-slate-700 text-slate-400">
                    <th className="p-3">Test</th><th className="p-3">Status</th>
                    <th className="p-3">Strategy</th><th className="p-3">Duration</th>
                    <th className="p-3">Repair</th><th className="p-3">Time</th>
                  </tr></thead>
                  <tbody>{history.map((run) => (
                    <tr key={run.id} className="border-b border-slate-800">
                      <td className="p-3">{run.test_name}</td>
                      <td className={`p-3 ${run.status === 'passed' ? 'text-emerald-400' : 'text-red-400'}`}>
                        {run.status}
                      </td>
                      <td className="p-3">{run.strategy || '—'}</td>
                      <td className="p-3">{run.duration_seconds}s</td>
                      <td className="p-3">{run.repaired === null ? 'Unknown' : run.repaired ? 'Confirmed' : 'No'}</td>
                      <td className="p-3">{new Date(run.created_at).toLocaleString()}</td>
                    </tr>
                  ))}</tbody>
                </table>
              </div>
            )}
          </section>
        )}

        {/* Test Runner + Self Healing */}

        <section className="mt-8 grid grid-cols-1 gap-6 xl:grid-cols-3">

          {/* Test Execution */}

          <div className="rounded-2xl border border-slate-800 bg-slate-900 p-7 xl:col-span-2">

            <div className="mb-6 flex items-center gap-3">
              <Play className="text-indigo-400" />

              <h3 className="text-xl font-semibold">
                Test Execution
              </h3>
            </div>

            <p className="mb-6 text-slate-400">
              Run automated browser tests using the OmniSight
              Playwright self-healing engine.
            </p>

            {/* Functional Run Test Button */}

            <button
              onClick={runTest}
              disabled={isRunning}
              className={`rounded-xl px-6 py-3 font-semibold text-white transition ${
                isRunning
                  ? 'cursor-not-allowed bg-indigo-500/50'
                  : 'bg-indigo-600 hover:bg-indigo-500'
              }`}
            >
              <span className="flex items-center gap-2">
                {isRunning ? (
                  <Loader2
                    size={18}
                    className="animate-spin"
                  />
                ) : (
                  <Play size={18} />
                )}

                {isRunning
                  ? 'Running Test...'
                  : 'Run Test'}
              </span>
            </button>

            {/* Loading State */}

            {isRunning && (
              <div
                role="status"
                className="mt-6 rounded-xl border border-indigo-500/30 bg-indigo-500/10 p-5"
              >
                <div className="flex items-center gap-3">
                  <Loader2
                    className="animate-spin text-indigo-400"
                    size={20}
                  />

                  <p className="text-sm text-indigo-300">
                    Playwright is executing your browser test...
                  </p>
                </div>
              </div>
            )}

            {/* Error State */}

            {testError && (
              <div
                role="alert"
                className="mt-6 rounded-xl border border-red-500/30 bg-red-500/10 p-5"
              >
                <div className="flex items-center gap-3">
                  <AlertTriangle
                    className="text-red-400"
                    size={20}
                  />

                  <p className="font-semibold text-red-400">
                    Test Execution Error
                  </p>
                </div>

                <p className="mt-3 text-sm text-red-300">
                  {testError}
                </p>
              </div>
            )}

            {/* Real Test Results */}

            {testResult && (
              <div
                className={`mt-6 rounded-xl border p-5 ${
                  testPassed
                    ? 'border-emerald-500/30 bg-emerald-500/10'
                    : 'border-red-500/30 bg-red-500/10'
                }`}
              >
                <div className="mb-5 flex items-center gap-3">
                  {testPassed ? (
                    <CheckCircle2
                      className="text-emerald-400"
                      size={23}
                    />
                  ) : (
                    <AlertTriangle
                      className="text-red-400"
                      size={23}
                    />
                  )}

                  <h4 className="text-lg font-semibold">
                    {testPassed
                      ? 'Test Passed'
                      : 'Test Did Not Pass'}
                  </h4>
                </div>

                <div className="space-y-3 text-sm">

                  <div className="flex justify-between gap-4">
                    <span className="text-slate-400">
                      Test
                    </span>

                    <span className="text-right font-medium">
                      {testResult.test ?? 'Unknown'}
                    </span>
                  </div>

                  <div className="flex justify-between gap-4">
                    <span className="text-slate-400">
                      Status
                    </span>

                    <span
                      className={
                        testPassed
                          ? 'font-medium text-emerald-400'
                          : 'font-medium text-red-400'
                      }
                    >
                      {testResult.status ?? 'Unknown'}
                    </span>
                  </div>

                  <div className="flex justify-between gap-4">
                    <span className="text-slate-400">
                      Locator Strategy
                    </span>

                    <span className="font-medium text-indigo-400">
                      {testResult.strategy ?? 'Not available'}
                    </span>
                  </div>

                  <div className="border-t border-slate-700 pt-3">
                    <p className="mb-2 text-slate-400">
                      Expected Result
                    </p>

                    <p className="break-words text-slate-200">
                      {testResult.expected ?? 'Not available'}
                    </p>
                  </div>

                  <div className="border-t border-slate-700 pt-3">
                    <p className="mb-2 text-slate-400">
                      Observed Result
                    </p>

                    <p className="break-words text-slate-200">
                      {testResult.observed ?? 'Not available'}
                    </p>
                  </div>

                </div>
              </div>
            )}

            <p className="mt-5 text-xs text-slate-500">
              Test results are generated by the FastAPI +
              Playwright backend. Executions are saved to local SQLite history.
            </p>
          </div>

          {/* Self-Healing Engine */}

          <div className="rounded-2xl border border-slate-800 bg-slate-900 p-7">

            <div className="mb-6 flex items-center gap-3">
              <ShieldCheck className="text-emerald-400" />

              <h3 className="text-xl font-semibold">
                Self-Healing Engine
              </h3>
            </div>

            <p className="text-sm leading-7 text-slate-400">
              OmniSight uses semantic locator recovery, DOM discovery,
              and validated repair execution to recover from UI changes.
            </p>

            <div className="mt-6 rounded-xl border border-slate-700 bg-slate-800/50 p-4">

              <div className="flex items-center gap-2">
                <Server
                  size={17}
                  className="text-indigo-400"
                />

                <p className="text-sm font-medium text-slate-300">
                  Backend Integration
                </p>
              </div>

              <p
                className={`mt-3 text-sm ${
                  backendStatus === 'connected'
                    ? 'text-emerald-400'
                    : backendStatus === 'checking'
                      ? 'text-amber-400'
                      : 'text-red-400'
                }`}
              >
                {backendStatus === 'connected'
                  ? 'FastAPI backend connected'
                  : backendStatus === 'checking'
                    ? 'Checking connection...'
                    : 'Backend connection unavailable'}
              </p>

              <p className="mt-3 text-xs leading-5 text-slate-500">
                Locator recovery and repair validation are handled
                by the backend engine.
              </p>
            </div>

            {testResult && (
              <div className="mt-4 rounded-xl border border-slate-700 bg-slate-800/50 p-4">
                <p className="text-sm font-medium text-slate-300">
                  Latest Test Strategy
                </p>

                <p className="mt-2 text-sm text-indigo-400">
                  {testResult.strategy ?? 'Not available'}
                </p>

                <p className="mt-2 text-xs text-slate-500">
                  A locator strategy does not necessarily mean
                  self-healing was triggered.
                </p>
              </div>
            )}

          </div>
        </section>

        {/* Footer */}

        <footer className="mt-10 text-center text-xs text-slate-600">
          OmniSight • Multimodal UI Testing & Self-Healing Platform
        </footer>

      </main>
    </div>
  )
}

export default App