import { useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { profilingApi, datasetsApi, type DataHealthReport } from '../api'
import { Loader2, AlertTriangle, CheckCircle, XCircle, Info } from 'lucide-react'

function ScoreCard({ label, score, weight }: { label: string; score: number; weight: string }) {
  const color = score >= 90 ? 'text-green-400' : score >= 70 ? 'text-yellow-400' : 'text-red-400'
  const bg = score >= 90 ? 'border-green-800' : score >= 70 ? 'border-yellow-800' : 'border-red-800'
  return (
    <div className={`score-card border ${bg}`}>
      <p className={`text-3xl font-bold ${color}`}>{score.toFixed(1)}</p>
      <p className="text-sm font-medium text-gray-300 mt-1">{label}</p>
      <p className="text-xs text-gray-500">{weight}</p>
    </div>
  )
}

function GradeChip({ grade }: { grade: string }) {
  const map: Record<string, string> = {
    A: 'bg-green-900 text-green-300 border-green-700',
    B: 'bg-blue-900 text-blue-300 border-blue-700',
    C: 'bg-yellow-900 text-yellow-300 border-yellow-700',
    D: 'bg-red-900 text-red-300 border-red-700',
    F: 'bg-red-950 text-red-400 border-red-800',
  }
  const cls = map[grade[0]] || 'bg-gray-800 text-gray-300 border-gray-700'
  return (
    <span className={`badge border px-3 py-1 text-sm font-semibold ${cls}`}>
      Grade {grade}
    </span>
  )
}

export default function HealthPage() {
  const [params] = useSearchParams()
  const datasetId = params.get('dataset') || 'default'

  const { data: report, isLoading, error } = useQuery({
    queryKey: ['health', datasetId],
    queryFn: () => profilingApi.profile(datasetId).then((r) => r.data),
    enabled: !!datasetId,
  })

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-32 gap-4">
        <Loader2 className="text-brand-500 animate-spin" size={36} />
        <p className="text-gray-400">Profiling dataset — running all 4 quality dimensions…</p>
      </div>
    )
  }

  if (error || !report) {
    return (
      <div className="card flex items-center gap-3 text-red-400 border-red-800">
        <AlertTriangle size={20} />
        <p>Failed to load health report. Make sure the backend is running.</p>
      </div>
    )
  }

  const { score } = report

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Data Health Report</h1>
          <p className="text-gray-400 mt-1">{report.dataset_name} · v{report.version_id}</p>
        </div>
        <GradeChip grade={score.grade} />
      </div>

      {/* Score Cards */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <div className="col-span-2 md:col-span-1 score-card border border-brand-700">
          <p className="text-4xl font-bold text-brand-400">{score.overall_health_score.toFixed(1)}</p>
          <p className="text-sm font-medium text-gray-300 mt-1">Overall Health</p>
          <p className="text-xs text-gray-500">0–100 Score</p>
        </div>
        <ScoreCard label="Completeness" score={score.completeness_score} weight="30%" />
        <ScoreCard label="Uniqueness" score={score.uniqueness_score} weight="25%" />
        <ScoreCard label="Validity" score={score.validity_score} weight="25%" />
        <ScoreCard label="Uniformity" score={score.outlier_score} weight="20%" />
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: 'Total Rows', value: report.total_rows.toLocaleString() },
          { label: 'Total Columns', value: report.total_columns },
          { label: 'Missing Cells', value: report.total_missing_cells.toLocaleString() },
          { label: 'Duplicate Rows', value: report.total_duplicate_rows.toLocaleString() },
        ].map(({ label, value }) => (
          <div key={label} className="card text-center">
            <p className="text-2xl font-bold text-white">{value}</p>
            <p className="text-xs text-gray-500 mt-1">{label}</p>
          </div>
        ))}
      </div>

      {/* Top Issues */}
      {report.top_issues.length > 0 && (
        <div className="card border-yellow-800">
          <div className="flex items-center gap-2 mb-3">
            <AlertTriangle size={18} className="text-yellow-400" />
            <h2 className="font-semibold text-white">Identified Health Anomalies</h2>
          </div>
          <ul className="space-y-2">
            {report.top_issues.map((issue, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-gray-300">
                <span className="text-yellow-500 mt-0.5">⚠</span>
                {issue}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Deductions */}
      {score.deductions.length > 0 && (
        <div className="card">
          <h2 className="font-semibold text-white mb-3">Score Deductions</h2>
          <div className="space-y-2">
            {score.deductions.map((d, i) => (
              <div key={i} className="flex items-start justify-between gap-4 text-sm py-2 border-b border-gray-800 last:border-0">
                <div>
                  <span className="badge bg-gray-800 text-gray-300">{d.dimension}</span>
                  <p className="text-gray-400 mt-1">{d.reason}</p>
                </div>
                <span className="text-red-400 font-medium flex-shrink-0">−{d.penalty.toFixed(1)}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Column Profiles */}
      <div className="card">
        <h2 className="font-semibold text-white mb-4">Column Profiles</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm" aria-label="Column profiles table">
            <thead>
              <tr className="text-left text-xs text-gray-500 border-b border-gray-800">
                <th className="pb-3 pr-4 font-medium">Column</th>
                <th className="pb-3 pr-4 font-medium">Type</th>
                <th className="pb-3 pr-4 font-medium">Nulls</th>
                <th className="pb-3 pr-4 font-medium">Uniques</th>
                <th className="pb-3 pr-4 font-medium">Outliers</th>
                <th className="pb-3 font-medium">Issues</th>
              </tr>
            </thead>
            <tbody>
              {Object.values(report.columns).map((col) => (
                <tr key={col.name} className="border-b border-gray-800 last:border-0 hover:bg-gray-800/50">
                  <td className="py-3 pr-4 font-medium text-white">{col.name}</td>
                  <td className="py-3 pr-4">
                    <span className="badge bg-gray-800 text-gray-400">{col.semantic_type}</span>
                  </td>
                  <td className="py-3 pr-4">
                    <span className={col.null_percentage > 5 ? 'text-yellow-400' : 'text-gray-300'}>
                      {col.null_count} ({col.null_percentage.toFixed(1)}%)
                    </span>
                  </td>
                  <td className="py-3 pr-4 text-gray-300">{col.unique_count}</td>
                  <td className="py-3 pr-4">
                    <span className={col.outlier_count > 0 ? 'text-orange-400' : 'text-gray-500'}>
                      {col.outlier_count}
                    </span>
                  </td>
                  <td className="py-3">
                    {col.invalid_count > 0 ? (
                      <span className="text-red-400 text-xs">{col.invalid_count} invalid values</span>
                    ) : (
                      <CheckCircle size={14} className="text-green-500" aria-label="No issues" />
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
