import { useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { edaApi } from '../api'
import { Loader2, BarChart3 } from 'lucide-react'

export default function EDAPage() {
  const [params] = useSearchParams()
  const datasetId = params.get('dataset') || 'default'

  const { data: summary, isLoading } = useQuery({
    queryKey: ['eda-summary', datasetId],
    queryFn: () => edaApi.summary(datasetId).then((r) => r.data),
  })

  if (isLoading) {
    return <div className="flex justify-center py-32"><Loader2 className="animate-spin text-brand-500" size={28} /></div>
  }

  if (!summary) return null

  const numericCols = Object.keys(summary.numeric)
  const catCols = Object.keys(summary.categorical)

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-white">Automated EDA</h1>
        <p className="text-gray-400 mt-1">{summary.row_count.toLocaleString()} rows · {summary.column_count} columns</p>
      </div>

      {/* Numeric Summary */}
      {numericCols.length > 0 && (
        <div className="card">
          <h2 className="font-semibold text-white mb-4">Numeric Columns</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-gray-500 border-b border-gray-800">
                  {['Column', 'Count', 'Mean', 'Std', 'Min', '50%', 'Max'].map((h) => (
                    <th key={h} className="pb-3 pr-4 font-medium">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {numericCols.map((col) => {
                  const s = summary.numeric[col]
                  return (
                    <tr key={col} className="border-b border-gray-800 last:border-0 hover:bg-gray-800/50">
                      <td className="py-2.5 pr-4 font-medium text-white">{col}</td>
                      <td className="py-2.5 pr-4 text-gray-300">{s.count?.toLocaleString() ?? '—'}</td>
                      <td className="py-2.5 pr-4 text-gray-300">{s.mean?.toFixed(2) ?? '—'}</td>
                      <td className="py-2.5 pr-4 text-gray-300">{s.std?.toFixed(2) ?? '—'}</td>
                      <td className="py-2.5 pr-4 text-gray-300">{s.min?.toFixed(2) ?? '—'}</td>
                      <td className="py-2.5 pr-4 text-gray-300">{s['50%']?.toFixed(2) ?? '—'}</td>
                      <td className="py-2.5 text-gray-300">{s.max?.toFixed(2) ?? '—'}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Categorical Summary */}
      {catCols.length > 0 && (
        <div className="card">
          <h2 className="font-semibold text-white mb-4">Categorical Columns</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {catCols.map((col) => {
              const s = summary.categorical[col]
              const topValues = Object.entries(s.top_values || {}).slice(0, 5)
              const total = Object.values(s.top_values || {}).reduce((a, b) => a + b, 0)
              return (
                <div key={col}>
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-medium text-white text-sm">{col}</span>
                    <span className="text-xs text-gray-500">{s.unique_count} unique</span>
                  </div>
                  <div className="space-y-1.5">
                    {topValues.map(([val, cnt]) => (
                      <div key={val} className="flex items-center gap-2 text-xs">
                        <div className="flex-1 h-5 bg-gray-800 rounded overflow-hidden relative">
                          <div
                            className="h-full bg-brand-700/60 rounded"
                            style={{ width: `${total > 0 ? (cnt / total) * 100 : 0}%` }}
                          />
                          <span className="absolute inset-0 flex items-center px-2 text-gray-200 font-medium">{val}</span>
                        </div>
                        <span className="text-gray-500 w-8 text-right">{cnt}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
