import { useEffect, useState } from 'react'

function formatLabel(value) {
  return String(value ?? 'Unknown').replaceAll('_', ' ')
}

export default function RecoveryRecommendations({ runId }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    setData(null)
    setError('')
  }, [runId])

  async function loadRecommendation() {
    setLoading(true)
    setError('')
    setData(null)

    try {
      const response = await fetch(`/api/history/runs/${runId}/recovery`)

      if (!response.ok) {
        throw new Error(`Recovery request failed: HTTP ${response.status}`)
      }

      const result = await response.json()

      if (!result.recovery) {
        throw new Error('Invalid recovery recommendation response')
      }

      setData(result.recovery)
    } catch (err) {
      setError(err.message || 'Unable to load recovery recommendations')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mt-6 rounded-xl border border-violet-500/30 bg-slate-900 p-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h5 className="text-lg font-semibold text-white">
            Recovery Recommendations
          </h5>
          <p className="mt-1 text-sm text-slate-400">
            Review suggested recovery actions before making changes.
          </p>
        </div>

        <button
          type="button"
          onClick={loadRecommendation}
          disabled={loading}
          className="rounded-lg bg-violet-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-violet-500 disabled:opacity-50"
        >
          {loading ? 'Loading...' : 'Get Recommendation'}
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
            <div className="rounded-lg bg-slate-950 p-4">
              <p className="text-xs text-slate-400">Recovery Strategy</p>
              <p className="mt-2 text-sm font-semibold capitalize text-violet-300">
                {formatLabel(data.strategy)}
              </p>
            </div>

            <div className="rounded-lg bg-slate-950 p-4">
              <p className="text-xs text-slate-400">Diagnostic Confidence</p>
              <p className="mt-2 text-sm font-semibold text-white">
                {typeof data.diagnostic_confidence === 'number'
                  ? `${Math.round(data.diagnostic_confidence * 100)}%`
                  : 'Not available'}
              </p>
            </div>
          </div>

          <div className="rounded-lg bg-slate-950 p-4">
            <p className="mb-2 text-sm font-semibold text-cyan-400">
              Recommended Action
            </p>
            <p className="text-sm text-slate-200">
              {data.action || 'No action available'}
            </p>
          </div>

          <div className="rounded-lg bg-slate-950 p-4">
            <p className="mb-2 text-sm font-semibold text-amber-400">
              Reason
            </p>
            <p className="text-sm text-slate-200">
              {data.reason || 'No explanation available'}
            </p>
          </div>

          <div className="rounded-lg bg-slate-950 p-4">
            <p className="mb-2 text-sm font-semibold text-emerald-400">
              Validation Requirements
            </p>

            {Array.isArray(data.validation) && data.validation.length > 0 ? (
              <ul className="list-disc space-y-2 pl-5 text-sm text-slate-300">
                {data.validation.map((step, index) => (
                  <li key={index}>{step}</li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-400">
                No additional validation steps.
              </p>
            )}
          </div>

          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-4">
            <p className="text-sm font-semibold text-amber-300">
              Automated Recovery: {data.automated_recovery_allowed ? 'Allowed' : 'Disabled'}
            </p>
            <p className="mt-2 text-xs text-slate-300">
              {data.requires_outcome_validation
                ? 'Outcome validation is required before confirming recovery.'
                : 'No recovery validation is currently required.'}
            </p>
          </div>
        </div>
      )}
    </div>
  )
}
