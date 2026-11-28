import { useState, useCallback } from 'react'
import { useQuery } from '@tanstack/react-query'
import { datasetsApi, profilingApi, type DatasetSummary } from '../api'
import { CloudUpload, Database, Loader2, AlertTriangle, ChevronRight } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

function HealthBar({ score }: { score: number | null }) {
  if (score === null) return <span className="text-gray-500 text-xs">Not profiled</span>
  const color = score >= 90 ? 'bg-green-500' : score >= 70 ? 'bg-yellow-500' : 'bg-red-500'
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1.5 bg-gray-700 rounded-full overflow-hidden">
        <div className={`h-full ${color} rounded-full transition-all`} style={{ width: `${score}%` }} />
      </div>
      <span className="text-xs text-gray-400 w-10 text-right">{score.toFixed(0)}</span>
    </div>
  )
}

export default function DatasetsPage() {
  const navigate = useNavigate()
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState('')
  const [dragOver, setDragOver] = useState(false)

  const { data: datasets, isLoading, refetch } = useQuery({
    queryKey: ['datasets'],
    queryFn: () => datasetsApi.list().then((r) => r.data),
  })

  const handleFile = useCallback(async (file: File) => {
    const ext = file.name.split('.').pop()?.toLowerCase()
    if (!['csv', 'xlsx', 'xls'].includes(ext || '')) {
      setUploadError('Only .csv, .xlsx, and .xls files are allowed.')
      return
    }
    setUploading(true)
    setUploadError('')
    try {
      await datasetsApi.upload(file)
      refetch()
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || 'Upload failed.'
      setUploadError(msg)
    } finally {
      setUploading(false)
    }
  }, [refetch])

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setDragOver(false)
    const file = e.dataTransfer.files[0]
    if (file) handleFile(file)
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-white">Datasets</h1>
        <p className="text-gray-400 mt-1">Upload CSV or Excel files to analyse.</p>
      </div>

      {/* Upload Zone */}
      <label
        htmlFor="file-upload"
        className={`card flex flex-col items-center justify-center gap-4 cursor-pointer border-2 border-dashed transition-colors min-h-[180px] ${
          dragOver ? 'border-brand-500 bg-brand-950/20' : 'border-gray-700 hover:border-gray-600'
        }`}
        onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        aria-label="Upload dataset file"
      >
        {uploading ? (
          <Loader2 className="text-brand-500 animate-spin" size={32} />
        ) : (
          <CloudUpload className="text-gray-500" size={32} />
        )}
        <div className="text-center">
          <p className="text-sm font-medium text-gray-300">
            {uploading ? 'Uploading...' : 'Drop a file here or click to browse'}
          </p>
          <p className="text-xs text-gray-500 mt-1">CSV, XLSX, XLS — up to 25 MB</p>
        </div>
        <input
          id="file-upload"
          type="file"
          accept=".csv,.xlsx,.xls"
          className="hidden"
          disabled={uploading}
          onChange={(e) => { const f = e.target.files?.[0]; if (f) handleFile(f) }}
        />
      </label>

      {uploadError && (
        <div role="alert" className="flex items-center gap-2 text-red-400 text-sm bg-red-950/50 border border-red-800 rounded-lg px-4 py-3">
          <AlertTriangle size={16} /> {uploadError}
        </div>
      )}

      {/* Dataset List */}
      {isLoading ? (
        <div className="flex justify-center py-16">
          <Loader2 className="text-brand-500 animate-spin" size={28} />
        </div>
      ) : !datasets?.length ? (
        <div className="text-center py-16 text-gray-500">
          <Database size={40} className="mx-auto mb-3 opacity-30" />
          <p>No datasets yet. Upload a file above to get started.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {datasets.map((ds) => (
            <button
              key={ds.dataset_id}
              onClick={() => navigate(`/health?dataset=${ds.dataset_id}`)}
              className="card w-full text-left hover:border-brand-700 transition-colors group"
            >
              <div className="flex items-center justify-between gap-4">
                <div className="flex items-center gap-3 min-w-0">
                  <Database size={18} className="text-brand-400 flex-shrink-0" />
                  <div className="min-w-0">
                    <p className="font-medium text-white truncate">{ds.name}</p>
                    <p className="text-xs text-gray-500 mt-0.5">
                      {ds.row_count.toLocaleString()} rows · {ds.col_count} cols · v{ds.active_version}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-4 flex-shrink-0">
                  <div className="w-32 hidden sm:block">
                    <HealthBar score={ds.health_score} />
                  </div>
                  <ChevronRight size={16} className="text-gray-600 group-hover:text-brand-400 transition-colors" />
                </div>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
