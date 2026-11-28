import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import { analystApi, type AnalystResponse } from '../api'
import { MessageSquare, Send, Loader2, AlertTriangle, ChevronDown, ChevronUp } from 'lucide-react'

const DEMO_QUESTIONS = [
  'What is the total revenue by category?',
  'Which product had the highest sales?',
  'Show the monthly revenue trend.',
  'What is the correlation between price and quantity?',
  'Which region has the most orders?',
]

function EvidenceCard({ result }: { result: AnalystResponse }) {
  const [showCalc, setShowCalc] = useState(false)

  return (
    <div className="card space-y-4">
      {/* Conclusion */}
      <div>
        <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Conclusion</p>
        <p className="text-white font-medium">{result.conclusion}</p>
      </div>

      {/* Operation + Columns */}
      <div className="flex flex-wrap gap-2">
        <span className="badge bg-brand-900 text-brand-300">{result.operation}</span>
        {result.columns_used.map((c) => (
          <span key={c} className="badge bg-gray-800 text-gray-300">{c}</span>
        ))}
        {result.used_fallback && (
          <span className="badge bg-yellow-900 text-yellow-300">Rule-based fallback</span>
        )}
      </div>

      {/* Calculation toggle */}
      <button
        onClick={() => setShowCalc(!showCalc)}
        className="flex items-center gap-1 text-xs text-gray-500 hover:text-gray-300 transition-colors"
      >
        {showCalc ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
        {showCalc ? 'Hide' : 'Show'} calculation
      </button>

      {showCalc && (
        <pre className="bg-gray-800 rounded-lg px-4 py-3 text-xs text-gray-300 overflow-x-auto">
          {result.calculation_performed}
        </pre>
      )}

      {/* Limitations */}
      {result.limitations && (
        <div className="text-xs text-gray-500 border-t border-gray-800 pt-3">
          ⚠ {result.limitations}
        </div>
      )}

      {/* Next question chip */}
      {result.suggested_next_question && (
        <div className="text-xs text-brand-400 border-t border-gray-800 pt-3">
          💡 Suggested: <em>{result.suggested_next_question}</em>
        </div>
      )}
    </div>
  )
}

export default function AnalystPage() {
  const [params] = useSearchParams()
  const datasetId = params.get('dataset') || 'default'
  const [question, setQuestion] = useState('')
  const [history, setHistory] = useState<{ q: string; r: AnalystResponse }[]>([])

  const ask = useMutation({
    mutationFn: (q: string) => analystApi.ask(datasetId, q).then((r) => r.data),
    onSuccess: (data) => {
      setHistory((prev) => [{ q: question, r: data }, ...prev])
      setQuestion('')
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (question.trim()) ask.mutate(question.trim())
  }

  return (
    <div className="max-w-3xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-white">AI Analyst</h1>
        <p className="text-gray-400 mt-1">
          Ask natural language questions. All answers are evidence-backed — no hallucinated numbers.
        </p>
      </div>

      {/* Demo chips */}
      <div className="flex flex-wrap gap-2">
        {DEMO_QUESTIONS.map((q) => (
          <button
            key={q}
            onClick={() => setQuestion(q)}
            className="text-xs px-3 py-1.5 rounded-full bg-gray-800 text-gray-300 hover:bg-gray-700 hover:text-white transition-colors"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Input */}
      <form onSubmit={handleSubmit} className="flex gap-3">
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask anything about your dataset…"
          className="input-field flex-1"
          aria-label="Question input"
          disabled={ask.isPending}
        />
        <button
          type="submit"
          className="btn-primary flex items-center gap-2"
          disabled={!question.trim() || ask.isPending}
          aria-label="Submit question"
        >
          {ask.isPending ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
          Ask
        </button>
      </form>

      {ask.isError && (
        <div className="flex items-center gap-2 text-red-400 text-sm bg-red-950/50 border border-red-800 rounded-lg px-4 py-3">
          <AlertTriangle size={16} /> Could not get an answer. Backend may be unavailable.
        </div>
      )}

      {/* History */}
      <div className="space-y-6">
        {history.map(({ q, r }, i) => (
          <div key={i}>
            <div className="flex items-start gap-3 mb-3">
              <MessageSquare size={16} className="text-brand-400 mt-0.5 flex-shrink-0" />
              <p className="text-white font-medium">{q}</p>
            </div>
            <EvidenceCard result={r} />
          </div>
        ))}
        {history.length === 0 && !ask.isPending && (
          <div className="text-center py-16 text-gray-600">
            <MessageSquare size={40} className="mx-auto mb-3 opacity-30" />
            <p>Ask a question above to see evidence-backed answers.</p>
          </div>
        )}
      </div>
    </div>
  )
}
