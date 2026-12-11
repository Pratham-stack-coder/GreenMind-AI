import { useQuery } from '@tanstack/react-query'
import { Leaf, Clock, Globe, Info } from 'lucide-react'
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer
} from 'recharts'
import { useAppStore } from '../store'
import { fetchCarbonCurve, fetchCarbonAnalytics, fetchRegions } from '../api/client'
import type { CarbonPoint } from '../types'

export default function CarbonIntelligencePage() {
  const { region, setRegion } = useAppStore()
  const days = 7

  const { data: curveData } = useQuery({
    queryKey: ['carbonCurve', region],
    queryFn: () => fetchCarbonCurve(region),
  })

  const { data: analyticsData } = useQuery({
    queryKey: ['carbonAnalytics', days, region],
    queryFn: () => fetchCarbonAnalytics(days, region),
  })

  const { data: regionsData } = useQuery({
    queryKey: ['regions'],
    queryFn: fetchRegions,
  })

  const curve: CarbonPoint[] = curveData?.curve || []
  const greenScore = curveData?.green_score
  const greenHoursPct = analyticsData?.green_hours_pct

  // Identify best green window
  const minHour = curve.length
    ? curve.reduce((prev, curr) => (curr.carbon_intensity_gco2_per_kwh < prev.carbon_intensity_gco2_per_kwh ? curr : prev), curve[0])
    : null

  return (
    <div className="animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between mb-4 flex-wrap gap-3">
        <div>
          <h1 style={{ fontSize: 22, fontWeight: 800 }}>Carbon Estimates &amp; Scheduling Heuristics</h1>
          <p className="text-secondary text-sm mt-1">
            Illustrative regional intensity curves and modeled workload-shift estimates (DEMO data)
          </p>
        </div>

        <div className="flex items-center gap-3">
          <label className="text-xs text-secondary font-medium">Select Region:</label>
          <select
            value={region}
            onChange={e => setRegion(e.target.value)}
            className="select text-xs"
            style={{ minWidth: 130 }}
          >
            {(regionsData?.regions || ['us-east', 'us-west', 'eu-west', 'ca-central', 'in-north']).map(r => (
              <option key={r} value={r}>
                {r.toUpperCase()}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Top metric cards */}
      <div className="grid-4 mb-4">
        <div className="card card-accent-emerald">
          <div className="text-xs text-muted mb-1 font-semibold uppercase">Illustrative Curve Score</div>
          <div className="text-3xl font-black text-emerald">
            {greenScore ?? '—'}
            <span style={{ fontSize: 16, color: 'var(--text-muted)' }}>/100</span>
          </div>
          <div className="text-xs text-emerald-700 mt-1">Heuristic score from a static curve</div>
        </div>

        <div className="card">
          <div className="text-xs text-muted mb-1 font-semibold uppercase">DEMO Hours Below Threshold</div>
          <div className="text-3xl font-black text-emerald">{greenHoursPct != null ? `${greenHoursPct}%` : '—'}</div>
          <div className="text-xs text-secondary mt-1">Static curve hours below 250 gCO₂/kWh</div>
        </div>

        <div className="card">
          <div className="text-xs text-muted mb-1 font-semibold uppercase">Lowest-Intensity Hour (DEMO)</div>
          <div className="text-3xl font-black text-emerald">
            {minHour ? `${minHour.hour}:00` : '—'}
          </div>
          <div className="text-xs text-secondary mt-1">
            {minHour ? `${minHour.carbon_intensity_gco2_per_kwh} gCO₂/kWh on the illustrative curve` : 'Curve unavailable'}
          </div>
        </div>

        <div className="card">
          <div className="text-xs text-muted mb-1 font-semibold uppercase">7-Day Modeled Estimate</div>
          <div className="text-3xl font-black text-amber">
            {analyticsData?.total_gco2 != null ? `${(analyticsData.total_gco2 / 1000).toFixed(1)} kg` : '—'}
          </div>
          <div className="text-xs text-secondary mt-1">Estimated reference workload; not metered emissions</div>
        </div>
      </div>

      {/* 24-Hour Carbon Intensity Curve Chart */}
      <div className="card mb-4">
        <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
          <div className="flex items-center gap-2">
            <Leaf size={16} color="var(--emerald-600)" />
            <h3 style={{ fontSize: 15, fontWeight: 700 }}>24-Hour Carbon Intensity Curve ({region})</h3>
          </div>
          <span className="badge badge-emerald">DEMO CURVE</span>
        </div>

        <div style={{ height: 230 }}>
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={curve.map(c => ({ hour: `${c.hour}:00`, intensity: c.carbon_intensity_gco2_per_kwh }))}>
              <defs>
                <linearGradient id="carbonGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#16a34a" stopOpacity={0.25} />
                  <stop offset="95%" stopColor="#16a34a" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
              <XAxis dataKey="hour" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
              <YAxis tick={{ fontSize: 11, fill: 'var(--text-muted)' }} domain={[0, 'auto']} />
              <Tooltip
                contentStyle={{ background: '#FFFFFF', border: '1px solid var(--border)', borderRadius: 8, color: 'var(--text-primary)' }}
                formatter={(val: any) => [`${val} gCO₂/kWh`, 'Grid Carbon Intensity']}
              />
              <Area type="monotone" dataKey="intensity" stroke="#16a34a" fill="url(#carbonGrad)" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Cleanest Regional Comparisons & Recommendations */}
      <div className="grid-2 mb-4">
        <div className="card">
          <div className="flex items-center gap-2 mb-3">
            <Globe size={16} color="var(--emerald-600)" />
            <h3 style={{ fontSize: 15, fontWeight: 700 }}>Curve Data Source</h3>
          </div>
          <p className="text-sm text-secondary" style={{ lineHeight: 1.6 }}>
            This build uses fixed, illustrative hourly curves defined in the backend. Region names map to broad demo profiles; they do not identify a cloud facility or report its live electricity mix.
          </p>
          <p className="text-xs text-muted mt-3">
            No provider telemetry, grid feed, workload energy meter, or independently verified regional comparison is connected.
          </p>
        </div>

        <div className="card">
          <div className="flex items-center gap-2 mb-3">
            <Clock size={16} color="var(--emerald-600)" />
            <h3 style={{ fontSize: 15, fontWeight: 700 }}>Time-Shift Scenario (Illustrative)</h3>
          </div>
          <div className="p-3 rounded mb-3" style={{ background: '#F0FDF4', border: '1px solid rgba(22,163,74,0.2)' }}>
            <div className="text-sm font-bold text-emerald mb-1">
              Example: compare the current hour with a lower-intensity hour
            </div>
            <p className="text-xs text-secondary" style={{ lineHeight: 1.5 }}>
              The page applies fixed arithmetic to a static intensity curve. It does not schedule workloads or measure emissions, savings, or SLA impact.
            </p>
          </div>

          <div className="space-y-2 text-xs text-secondary">
            <div className="flex items-center gap-2">
              <Info size={13} color="var(--emerald-600)" />
              <span>No Kubernetes or cloud job scheduler is connected</span>
            </div>
            <div className="flex items-center gap-2">
              <Info size={13} color="var(--emerald-600)" />
              <span>No live electricity-intensity feed is configured</span>
            </div>
            <div className="flex items-center gap-2">
              <Info size={13} color="var(--emerald-600)" />
              <span>No automatic workload deferral is implemented</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
