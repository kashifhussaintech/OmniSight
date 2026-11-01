import { useEffect, useState } from 'react'

function formatLabel(value) {
  return String(value ?? 'Unknown').replaceAll('_', ' ')
}

export default function RecoveryOrchestration({ runId }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    setData(null)
    setError('')
  }, [runId])

  useEffect(() => {
    return () => {
      setData(null)
    }
  }, [])

  async function loadOrchestration() {
    setLoading(true)
    setError('')
    setData(null)

    try {
      const response = await fetch(
        `/api/history/runs/${runId}/orchestration`
      )

      if (!response.ok) {
        throw new Error(`Orchestration request failed: HTTP ${response.status}`)
      }

      const result = await response.json()

      if (!result.analysis || !result.recommendation) {
        throw new Error('Invalid orchestration response')
      }

      setData(result)
    } catch (err) {
      setError(err.message || 'Unable to load orchestration details')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mt-6 rounded-xl border border-cyan-500/30 bg-slate-900 p-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h5 className="text-lg font-semibold text-white">
            Recovery Orchestration
          </h5>
          <p className="mt-1 text-sm text-slate-400">
            Review recovery decisions and validation requirements.
          </p>
        </div>

        <button
          type="button"
          onClick={loadOrchestration}
          disabled={loading}
          className="rounded-lg bg-cyan-600 px-4 py-2 text-sm font-medium text-white hover:bg-cyan-500 disabled:opacity-50"
        >
          {loading ? 'Loading...' : 'View Orchestration'}
        </button>
      </div>

      {error && (
        <p role="alert" className="mt-4 text-sm text-red-400">
          {error}
        </p>
      )}

      {data && (
        <div className="mt-5 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <InfoCard label="Failure Category" value={formatLabel(data.analysis.category)} />
            <InfoCard label="Severity" value={formatLabel(data.analysis.severity)} />
            <InfoCard label="Recovery Strategy" value={formatLabel(data.recommendation.strategy)} />
            <InfoCard label="Diagnostic Confidence" value={
              typeof data.analysis.confidence === 'number'
                ? `${Math.round(data.analysis.confidence * 100)}%`
                : 'Not available'
            } />
            <InfoCard label="Orchestration Status" value={formatLabel(data.orchestration_status)} />
            <InfoCard label="Automated Recovery" value={
              data.automated_recovery_executed ? 'Executed' : 'Not Executed'
            } />
            <InfoCard label="Repair Verification" value={
              data.repair_verified ? 'Verified' : 'Not Verified'
            } />
          </div>

          <div className="rounded-lg bg-slate-950 p-4">
            <p className="mb-2 text-sm font-semibold text-cyan-400">
              Recommended Next Step
            </p>
            <p className="text-sm text-slate-200">
              {data.next_step || 'No further action required.'}
            </p>
          </div>

          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-4">
            <p className="text-sm font-semibold text-amber-300">
              Recovery Safety Status
            </p>
            <p className="mt-2 text-xs text-slate-300">
              Automated recovery remains disabled until explicitly authorized
              and independently validated.
            </p>
          </div>
        </div>
      )}
    </div>
  )
}

function InfoCard({ label, value }) {
  return (
    <div className="rounded-lg bg-slate-950 p-4">
      <p className="text-xs text-slate-400">{label}</p>
      <p className="mt-2 text-sm font-semibold capitalize text-white">
        {value}
      </p>
    </div>
  )
}
