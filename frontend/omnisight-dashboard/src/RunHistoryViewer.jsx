import RecoveryOrchestration from './RecoveryOrchestration'
import RecoveryRecommendations from './RecoveryRecommendations'
import { useEffect, useState } from 'react'
import { AlertTriangle, ChevronRight, History, Loader2, X } from 'lucide-react'

const filters = ['all', 'passed', 'failed', 'error']

function displayValue(value) {
  if (value === null || value === undefined || value === '') {
    return 'Not available'
  }
  return String(value)
}

function repairLabel(value) {
  if (value === null || value === undefined) return 'Unknown'
  return value ? 'Confirmed' : 'No repair confirmed'
}

function DetailRow({ label, value }) {
  return (
    <div className="border-b border-slate-800 py-3">
      <p className="mb-1 text-xs text-slate-400">{label}</p>
      <p className="break-words text-sm text-slate-100">
        {displayValue(value)}
      </p>
    </div>
  )
}


function FailureAnalysisPanel({ runId }) {
  const [analysis, setAnalysis] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function analyzeExecution() {
    setLoading(true)
    setError('')
    setAnalysis(null)

    try {
      const response = await fetch(
        `/api/history/runs/${runId}/analysis`
      )

      if (!response.ok) {
        throw new Error(
          `Failure analysis request failed: HTTP ${response.status}`
        )
      }

      const result = await response.json()

      if (!result.analysis) {
        throw new Error('Invalid failure analysis response')
      }

      setAnalysis(result.analysis)
    } catch (err) {
      setError(err.message || 'Unable to analyze execution')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mt-6 rounded-xl border border-cyan-500/30 bg-slate-900 p-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h5 className="text-lg font-semibold text-white">
            Failure Analysis
          </h5>
          <p className="mt-1 text-sm text-slate-400">
            Evidence-based diagnostics and repair recommendations.
          </p>
        </div>

        <button
          type="button"
          onClick={analyzeExecution}
          disabled={loading}
          className="rounded-lg bg-cyan-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-cyan-500 disabled:opacity-50"
        >
          {loading ? 'Analyzing...' : 'Analyze Execution'}
        </button>
      </div>

      {error && (
        <p role="alert" className="mt-4 text-sm text-red-400">
          {error}
        </p>
      )}

      {analysis && (
        <div className="mt-5 space-y-4">
          <div className="grid gap-3 sm:grid-cols-3">
            <DetailRow
              label="Failure Category"
              value={analysis.category.replaceAll('_', ' ')}
            />
            <DetailRow
              label="Severity"
              value={analysis.severity}
            />
            <DetailRow
              label="Rule Confidence"
              value={`${Math.round(analysis.confidence * 100)}%`}
            />
          </div>

          <div className="rounded-lg bg-slate-950 p-4">
            <p className="mb-2 text-sm font-semibold text-cyan-400">
              Likely Cause
            </p>
            <p className="break-words text-sm text-slate-200">
              {analysis.cause}
            </p>
          </div>

          <div className="rounded-lg bg-slate-950 p-4">
            <p className="mb-2 text-sm font-semibold text-emerald-400">
              Recommended Action
            </p>
            <p className="break-words text-sm text-slate-200">
              {analysis.recommendation}
            </p>
          </div>

          {analysis.evidence?.length > 0 && (
            <div className="rounded-lg bg-slate-950 p-4">
              <p className="mb-3 text-sm font-semibold text-amber-400">
                Supporting Evidence
              </p>

              <ul className="space-y-2">
                {analysis.evidence.map((item, index) => (
                  <li
                    key={index}
                    className="break-words text-sm text-slate-300"
                  >
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <p className="text-xs text-slate-500">
            Diagnostics are based on recorded execution evidence
            and predefined rules. Recommendations require review
            before applying changes.
          </p>
        </div>
      )}
    </div>
  )
}

export default function RunHistoryViewer({ refreshKey = 0 }) {
  const [filter, setFilter] = useState('all')
  const [runs, setRuns] = useState([])
  const [selectedRun, setSelectedRun] = useState(null)
  const [loading, setLoading] = useState(true)
  const [detailsLoading, setDetailsLoading] = useState(false)
  const [error, setError] = useState('')
  const [detailsError, setDetailsError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    async function loadRuns() {
      try {
        setLoading(true)
        setError('')

        const query = filter === 'all'
          ? ''
          : `?status=${encodeURIComponent(filter)}`

        const response = await fetch(
          `/api/history/runs${query}`,
          { signal: controller.signal }
        )

        if (!response.ok) {
          throw new Error(`History request failed: ${response.status}`)
        }

        const data = await response.json()

        if (!Array.isArray(data)) {
          throw new Error('Invalid history response')
        }

        if (!controller.signal.aborted) {
          setRuns(data)
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err.message || 'Unable to load history')
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      }
    }

    loadRuns()

    const interval = setInterval(loadRuns, 10000)

    return () => {
      controller.abort()
      clearInterval(interval)
    }
  }, [filter, refreshKey])

  async function openDetails(runId) {
    setSelectedRun(null)
    setDetailsError('')
    setDetailsLoading(true)

    try {
      const response = await fetch(`/api/history/runs/${runId}`)

      if (!response.ok) {
        throw new Error(`Unable to retrieve run #${runId}`)
      }

      const data = await response.json()
      setSelectedRun(data)
    } catch (err) {
      setDetailsError(err.message || 'Unable to load run details')
    } finally {
      setDetailsLoading(false)
    }
  }

  return (
    <section className="mt-8 rounded-2xl border border-slate-800 bg-slate-900 p-6">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <History className="text-indigo-400" size={22} />
            <h3 className="text-xl font-semibold">
              Test Execution History
            </h3>
          </div>
          <p className="mt-2 text-sm text-slate-400">
            Explore recorded executions and inspect individual results.
          </p>
        </div>

        <span className="rounded-lg bg-slate-800 px-3 py-2 text-sm text-slate-300">
          {runs.length} records displayed
        </span>
      </div>

      <div className="mb-6 flex flex-wrap gap-2">
        {filters.map((status) => (
          <button
            key={status}
            type="button"
            onClick={() => setFilter(status)}
            className={`rounded-lg px-4 py-2 text-sm font-medium capitalize transition ${
              filter === status
                ? 'bg-indigo-600 text-white'
                : 'bg-slate-800 text-slate-400 hover:bg-slate-700 hover:text-white'
            }`}
          >
            {status}
          </button>
        ))}
      </div>

      {error && (
        <div role="alert" className="mb-4 flex items-center gap-2 text-sm text-red-400">
          <AlertTriangle size={18} />
          {error}
        </div>
      )}

      {loading && (
        <div role="status" className="flex items-center gap-2 py-8 text-slate-400">
          <Loader2 className="animate-spin" size={20} />
          Loading execution history...
        </div>
      )}

      {!loading && !error && runs.length === 0 && (
        <p className="py-8 text-center text-slate-400">
          No test executions found for this filter.
        </p>
      )}

      {!loading && !error && runs.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-700 text-slate-400">
                <th className="p-3">Run ID</th>
                <th className="p-3">Test</th>
                <th className="p-3">Status</th>
                <th className="p-3">Duration</th>
                <th className="p-3">Executed At</th>
                <th className="p-3">Details</th>
              </tr>
            </thead>

            <tbody>
              {runs.map((run) => (
                <tr
                  key={run.id}
                  className="border-b border-slate-800 transition hover:bg-slate-800/50"
                >
                  <td className="p-3 text-slate-400">#{run.id}</td>
                  <td className="p-3 font-medium">{run.test_name}</td>
                  <td className={`p-3 capitalize ${
                    run.status === 'passed'
                      ? 'text-emerald-400'
                      : 'text-red-400'
                  }`}>
                    {run.status}
                  </td>
                  <td className="p-3">{run.duration_seconds}s</td>
                  <td className="p-3 text-slate-400">
                    {new Date(run.created_at).toLocaleString()}
                  </td>
                  <td className="p-3">
                    <button
                      type="button"
                      onClick={() => openDetails(run.id)}
                      className="flex items-center gap-1 text-indigo-400 hover:text-indigo-300"
                    >
                      View
                      <ChevronRight size={16} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {detailsLoading && (
        <div role="status" className="mt-6 flex items-center gap-2 text-indigo-400">
          <Loader2 className="animate-spin" size={18} />
          Loading execution details...
        </div>
      )}

      {detailsError && (
        <p role="alert" className="mt-6 text-sm text-red-400">
          {detailsError}
        </p>
      )}

      {selectedRun && (
        <div className="mt-8 rounded-xl border border-indigo-500/30 bg-slate-950 p-6">
          <div className="mb-5 flex items-center justify-between">
            <div>
              <p className="text-xs text-indigo-400">
                EXECUTION DETAILS
              </p>
              <h4 className="mt-1 text-lg font-semibold">
                Run #{selectedRun.id}
              </h4>
            </div>

            <button
              type="button"
              onClick={() => setSelectedRun(null)}
              aria-label="Close execution details"
              className="rounded-lg p-2 text-slate-400 hover:bg-slate-800"
            >
              <X size={20} />
            </button>
          </div>

          <div className="grid gap-x-8 md:grid-cols-2">
            <DetailRow label="Test Name" value={selectedRun.test_name} />
            <DetailRow label="Status" value={selectedRun.status} />
            <DetailRow label="Locator Strategy" value={selectedRun.strategy} />
            <DetailRow
              label="Execution Duration"
              value={`${selectedRun.duration_seconds}s`}
            />
            <DetailRow
              label="Repair Status"
              value={repairLabel(selectedRun.repaired)}
            />
            <DetailRow
              label="Executed At"
              value={new Date(selectedRun.created_at).toLocaleString()}
            />
            <DetailRow
              label="Expected Result"
              value={selectedRun.expected}
            />
            <DetailRow
              label="Observed Result"
              value={selectedRun.observed}
            />
          </div>

          <div className="mt-6 rounded-xl border border-emerald-500/30 bg-slate-900 p-5">
            <h5 className="text-lg font-semibold text-white">
              Semantic Recovery Details
            </h5>
            <p className="mt-1 text-sm text-slate-400">
              Actual recovery results recorded during browser execution.
            </p>

            <div className="mt-4 grid gap-x-8 md:grid-cols-2">
              <DetailRow
                label="Element Healed"
                value={
                  selectedRun.healed == null
                    ? 'Unknown'
                    : selectedRun.healed ? 'Yes' : 'No'
                }
              />
              <DetailRow
                label="Repair Verified"
                value={
                  selectedRun.repair_verified == null
                    ? 'Unknown'
                    : selectedRun.repair_verified ? 'Yes' : 'No'
                }
              />
              <DetailRow
                label="Recovery Confidence"
                value={
                  selectedRun.confidence == null
                    ? 'Not available'
                    : `${Math.round(selectedRun.confidence * 100)}%`
                }
              />
              <DetailRow
                label="Repair Reason"
                value={selectedRun.repair_reason}
              />
            </div>

            <div className="mt-4 rounded-lg bg-slate-950 p-4">
              <p className="mb-2 text-sm font-semibold text-emerald-400">
                Recovery Explanation
              </p>
              <p className="break-words text-sm text-slate-200">
                {displayValue(selectedRun.explanation)}
              </p>
            </div>
          </div>
          <RecoveryRecommendations key={selectedRun.id} runId={selectedRun.id} />

          <RecoveryOrchestration key={selectedRun.id} runId={selectedRun.id} />

          <FailureAnalysisPanel
            key={selectedRun.id}
            runId={selectedRun.id}
          />

          {selectedRun.error && (
            <div className="mt-5 rounded-lg border border-red-500/30 bg-red-500/10 p-4">
              <p className="mb-2 font-semibold text-red-400">
                Execution Error
              </p>
              <p className="break-words text-sm text-red-300">
                {selectedRun.error}
              </p>
            </div>
          )}
        </div>
      )}
    </section>
  )
}


