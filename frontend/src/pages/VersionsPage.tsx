import { useSearchParams } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import { datasetsApi, type VersionInfo } from '../api'
import { History, Loader2, GitBranch, CheckCircle } from 'lucide-react'
import { useState } from 'react'

export default function VersionsPage() {
  const [params] = useSearchParams()
  const datasetId = params.get('dataset') || 'default'
  const [switching, setSwitching] = useState('')

  const { data: versions, isLoading, refetch } = useQuery({
    queryKey: ['versions', datasetId],
    queryFn: () => datasetsApi.versions(datasetId).then((r) => r.data),
  })

  const switchMutation = useMutation({
    mutationFn: (version_id: string) => datasetsApi.switchVersion(datasetId, version_id),
    onSuccess: () => { setSwitching(''); refetch() },
  })

  return (
    <div className="max-w-3xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-white">Version History</h1>
        <p className="text-gray-400 mt-1">Non-destructive dataset snapshots. Roll back at any time.</p>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-16"><Loader2 className="animate-spin text-brand-500" size={28} /></div>
      ) : (
        <div className="relative">
          <div className="absolute left-4 top-0 bottom-0 w-0.5 bg-gray-800" />
          <div className="space-y-6">
            {(versions || []).map((v, i) => (
              <div key={v.version_id} className="relative flex gap-6 pl-10">
                {/* Timeline dot */}
                <div className="absolute left-3 top-3 w-2.5 h-2.5 rounded-full bg-brand-500 border-2 border-gray-900" />
                <div className="card flex-1">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2 mb-1">
                        <span className="font-mono text-sm font-bold text-brand-400">{v.version_id}</span>
                        {i === 0 && <span className="badge bg-green-900 text-green-300">Active</span>}
                      </div>
                      <p className="text-white font-medium">{v.name}</p>
                      <p className="text-xs text-gray-500 mt-1">
                        {v.rows.toLocaleString()} rows · {v.cols} cols
                        {v.health_score != null && ` · Health: ${v.health_score.toFixed(1)}`}
                      </p>
                      <p className="text-xs text-gray-600 mt-0.5">{v.created_at}</p>
                    </div>
                    {i !== 0 && (
                      <button
                        onClick={() => { setSwitching(v.version_id); switchMutation.mutate(v.version_id) }}
                        disabled={switchMutation.isPending && switching === v.version_id}
                        className="btn-secondary text-xs flex-shrink-0"
                      >
                        {switchMutation.isPending && switching === v.version_id
                          ? <Loader2 size={12} className="animate-spin" />
                          : 'Switch to this'}
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
