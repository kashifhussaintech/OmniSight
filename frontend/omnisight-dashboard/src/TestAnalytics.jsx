import { useEffect, useState } from 'react'
import {
  ResponsiveContainer,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  BarChart,
  Bar,
  LineChart,
  Line,
} from 'recharts'
import { Activity, CheckCircle2, Clock3, RefreshCw, ShieldCheck } from 'lucide-react'

const PERIODS = [7, 30, 90]

function MetricCard({ title, value, icon: Icon }) {
  return (
    <div className="rounded-xl border border-slate-700 bg-slate-900 p-5">
      <div className="mb-3 flex items-center gap-2 text-slate-400">
        <Icon size={18} />
        <span className="text-sm">{title}</span>
      </div>
      <p className="text-3xl font-semibold text-white">{value}</p>
    </div>
  )
}

export default function TestAnalytics() {
  const [days, setDays] = useState(7)
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function loadAnalytics() {
      setLoading(true)
      setError('')

      try {
        const response = await fetch(
          `/api/analytics/executions?days=${days}`,
          { signal: controller.signal }
        )

        if (!response.ok) {
          throw new Error(`Analytics API returned HTTP ${response.status}`)
        }

        const result = await response.json()
        setData(result)
      } catch (err) {
        if (err.name !== 'AbortError') {
          setError(err.message || 'Unable to load analytics')
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      }
    }

    loadAnalytics()

    return () => controller.abort()
  }, [days, refreshKey])

  const summary = data?.summary
  const trend = data?.daily_trend ?? []

  const chartData = trend.map((item) => ({
    ...item,
    label: item.date.slice(5),
  }))

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white">
            Test Execution Analytics
          </h2>
          <p className="mt-1 text-sm text-slate-400">
            Historical insights from recorded OmniSight executions.
          </p>
        </div>

        <div className="flex items-center gap-2">
          {PERIODS.map((period) => (
            <button
              key={period}
              type="button"
              onClick={() => setDays(period)}
              className={`rounded-lg px-3 py-2 text-sm ${
                days === period
                  ? 'bg-cyan-500 text-slate-950'
                  : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
              }`}
            >
              {period} days
            </button>
          ))}

          <button
            type="button"
            onClick={() => setRefreshKey((value) => value + 1)}
            aria-label="Refresh analytics"
            className="rounded-lg bg-slate-800 p-2 text-slate-300 hover:bg-slate-700"
          >
            <RefreshCw size={18} />
          </button>
        </div>
      </div>

      {loading && (
        <p className="text-slate-400">Loading analytics...</p>
      )}

      {error && (
        <div className="rounded-xl border border-red-500/30 bg-red-950/30 p-4 text-red-300">
          {error}
        </div>
      )}

      {!loading && !error && data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard
              title="Total Executions"
              value={summary.total}
              icon={Activity}
            />
            <MetricCard
              title="Pass Rate"
              value={`${summary.pass_rate}%`}
              icon={CheckCircle2}
            />
            <MetricCard
              title="Average Duration"
              value={`${summary.average_duration}s`}
              icon={Clock3}
            />
            <MetricCard
              title="Confirmed Repairs"
              value={summary.confirmed_repairs}
              icon={ShieldCheck}
            />
          </div>

          <div className="grid gap-6 xl:grid-cols-2">
            <section className="rounded-xl border border-slate-700 bg-slate-900 p-5">
              <h3 className="mb-5 text-lg font-semibold text-white">
                Daily Execution Results
              </h3>

              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                    <XAxis dataKey="label" stroke="#94a3b8" />
                    <YAxis allowDecimals={false} stroke="#94a3b8" />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="passed" name="Passed" fill="#22c55e" />
                    <Bar dataKey="failed" name="Failed" fill="#ef4444" />
                    <Bar dataKey="errors" name="Errors" fill="#f59e0b" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="rounded-xl border border-slate-700 bg-slate-900 p-5">
              <h3 className="mb-5 text-lg font-semibold text-white">
                Average Execution Duration
              </h3>

              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                    <XAxis dataKey="label" stroke="#94a3b8" />
                    <YAxis stroke="#94a3b8" />
                    <Tooltip />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="average_duration"
                      name="Duration (seconds)"
                      stroke="#38bdf8"
                      strokeWidth={3}
                      connectNulls
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="rounded-xl border border-slate-700 bg-slate-900 p-5 xl:col-span-2">
              <h3 className="mb-5 text-lg font-semibold text-white">
                Daily Pass Rate
              </h3>

              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                    <XAxis dataKey="label" stroke="#94a3b8" />
                    <YAxis domain={[0, 100]} stroke="#94a3b8" />
                    <Tooltip />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="pass_rate"
                      name="Pass Rate (%)"
                      stroke="#a78bfa"
                      strokeWidth={3}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </section>
          </div>

          {summary.total === 0 && (
            <p className="rounded-xl border border-slate-700 bg-slate-900 p-4 text-slate-400">
              No recorded test executions exist for this period.
              Run an OmniSight test to generate analytics.
            </p>
          )}
        </>
      )}
    </div>
  )
}
