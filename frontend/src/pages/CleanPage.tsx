import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import { cleaningApi, type CleaningRecipe, type CleaningResult } from '../api'
import { FlaskConical, Loader2, CheckCircle, AlertTriangle, ChevronUp, ChevronDown } from 'lucide-react'

export default function CleanPage() {
  const [params] = useSearchParams()
  const datasetId = params.get('dataset') || 'default'
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [result, setResult] = useState<CleaningResult | null>(null)
  const [expanded, setExpanded] = useState<string | null>(null)

  const { data: recipes, isLoading } = useQuery({
    queryKey: ['recipes', datasetId],
    queryFn: () => cleaningApi.recipes(datasetId).then((r) => r.data),
  })

  const execute = useMutation({
    mutationFn: () => cleaningApi.execute(datasetId, [...selected]).then((r) => r.data),
    onSuccess: (data) => setResult(data),
  })

  const toggleRecipe = (id: string) => {
    setSelected((prev) => {
      const next = new Set(prev)
      next.has(id) ? next.delete(id) : next.add(id)
      return next
    })
  }

  const selectAll = () => setSelected(new Set(recipes?.map((r) => r.recipe_id) || []))
  const clearAll = () => setSelected(new Set())

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-white">Cleaning Studio</h1>
        <p className="text-gray-400 mt-1">
          Select recipes to apply. All changes are non-destructive — a new version is created.
        </p>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-16"><Loader2 className="text-brand-500 animate-spin" size={28} /></div>
      ) : !recipes?.length ? (
        <div className="card text-center text-gray-500 py-12">
          <CheckCircle size={36} className="mx-auto mb-3 text-green-500 opacity-60" />
          <p>No cleaning issues detected. Your dataset looks clean!</p>
        </div>
      ) : (
        <>
          {/* Recipe List */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-sm text-gray-400">{selected.size} of {recipes.length} recipes selected</p>
              <div className="flex gap-2">
                <button onClick={selectAll} className="text-xs text-brand-400 hover:underline">Select all</button>
                <span className="text-gray-600">·</span>
                <button onClick={clearAll} className="text-xs text-gray-400 hover:underline">Clear</button>
              </div>
            </div>

            {recipes.map((r) => (
              <div key={r.recipe_id} className={`card cursor-pointer transition-colors ${selected.has(r.recipe_id) ? 'border-brand-600' : ''}`}>
                <div
                  className="flex items-start gap-4"
                  role="checkbox"
                  aria-checked={selected.has(r.recipe_id)}
                  onClick={() => toggleRecipe(r.recipe_id)}
                >
                  <input
                    type="checkbox"
                    checked={selected.has(r.recipe_id)}
                    onChange={() => toggleRecipe(r.recipe_id)}
                    className="mt-1 accent-brand-500"
                    aria-label={`Select recipe: ${r.description}`}
                  />
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="badge bg-brand-900 text-brand-300">{r.action_type}</span>
                      {r.column && <span className="badge bg-gray-800 text-gray-300">{r.column}</span>}
                    </div>
                    <p className="text-sm text-white font-medium">{r.description}</p>
                    {r.estimated_impact && (
                      <p className="text-xs text-gray-500 mt-1">Expected impact: {r.estimated_impact}</p>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Execute Button */}
          <button
            onClick={() => execute.mutate()}
            disabled={selected.size === 0 || execute.isPending}
            className="btn-primary flex items-center gap-2"
          >
            {execute.isPending ? <Loader2 size={16} className="animate-spin" /> : <FlaskConical size={16} />}
            Apply {selected.size} Recipe{selected.size !== 1 ? 's' : ''}
          </button>

          {/* Result */}
          {result && (
            <div className="card border-green-800">
              <div className="flex items-center gap-2 mb-4">
                <CheckCircle size={18} className="text-green-400" />
                <h2 className="font-semibold text-white">Cleaning Complete — {result.new_version_id}</h2>
              </div>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                {[
                  { label: 'Rows Before', value: result.rows_before.toLocaleString() },
                  { label: 'Rows After', value: result.rows_after.toLocaleString() },
                  { label: 'Score Before', value: result.previous_health_score?.toFixed(1) ?? '—' },
                  { label: 'Score After', value: result.new_health_score?.toFixed(1) ?? '—' },
                ].map(({ label, value }) => (
                  <div key={label} className="text-center">
                    <p className="text-xl font-bold text-white">{value}</p>
                    <p className="text-xs text-gray-500">{label}</p>
                  </div>
                ))}
              </div>
              {result.diffs.map((d, i) => (
                <div key={i} className="text-sm border-t border-gray-800 pt-3 mt-3">
                  <div className="flex items-center justify-between">
                    <span className="badge bg-gray-800 text-gray-300">{d.action_type}{d.column ? ` · ${d.column}` : ''}</span>
                    <span className="text-gray-400 text-xs">{d.affected_rows_count} rows affected</span>
                  </div>
                  <p className="text-gray-400 text-xs mt-1">{d.details}</p>
                </div>
              ))}
            </div>
          )}

          {execute.isError && (
            <div className="card border-red-800 flex items-center gap-2 text-red-400">
              <AlertTriangle size={16} /> Cleaning failed. Check backend logs.
            </div>
          )}
        </>
      )}
    </div>
  )
}
