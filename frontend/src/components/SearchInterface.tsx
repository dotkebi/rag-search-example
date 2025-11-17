'use client'

import { useState } from 'react'
import { FiSearch, FiLoader } from 'react-icons/fi'
import axios from 'axios'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface SearchResult {
  id: string
  text: string
  score: number
  metadata: {
    filename: string
    chunk_index: number
    total_chunks: number
  }
}

interface SearchResponse {
  query: string
  results: SearchResult[]
  answer: string | null
  response_time_ms: number
}

export default function SearchInterface() {
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<SearchResponse | null>(null)
  const [error, setError] = useState('')

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim()) return

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const response = await axios.post(`${API_URL}/search/query`, {
        query: query,
        top_k: 5,
        use_rag: true
      })
      setResult(response.data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Search failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Search Form */}
      <div className="bg-white rounded-lg shadow-lg p-6">
        <form onSubmit={handleSearch}>
          <div className="flex gap-3">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="질문을 입력하세요..."
              className="flex-1 px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none"
            />
            <button
              type="submit"
              disabled={loading}
              className="px-6 py-3 bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:bg-gray-400 flex items-center gap-2 transition-colors"
            >
              {loading ? (
                <>
                  <FiLoader className="animate-spin" />
                  검색중...
                </>
              ) : (
                <>
                  <FiSearch />
                  검색
                </>
              )}
            </button>
          </div>
        </form>
      </div>

      {/* Error Message */}
      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded-lg">
          {error}
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="space-y-6">
          {/* Answer */}
          {result.answer && (
            <div className="bg-white rounded-lg shadow-lg p-6">
              <h2 className="text-xl font-semibold text-gray-800 mb-3">
                답변
              </h2>
              <p className="text-gray-700 leading-relaxed whitespace-pre-wrap">
                {result.answer}
              </p>
              <div className="mt-4 text-sm text-gray-500">
                응답 시간: {result.response_time_ms}ms
              </div>
            </div>
          )}

          {/* Source Documents */}
          <div className="bg-white rounded-lg shadow-lg p-6">
            <h2 className="text-xl font-semibold text-gray-800 mb-4">
              참고 문서 ({result.results.length})
            </h2>
            <div className="space-y-4">
              {result.results.map((doc, idx) => (
                <div
                  key={doc.id}
                  className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow"
                >
                  <div className="flex justify-between items-start mb-2">
                    <div className="text-sm font-medium text-blue-600">
                      {doc.metadata.filename}
                    </div>
                    <div className="text-sm text-gray-500">
                      유사도: {(doc.score * 100).toFixed(1)}%
                    </div>
                  </div>
                  <p className="text-gray-700 text-sm leading-relaxed">
                    {doc.text}
                  </p>
                  <div className="mt-2 text-xs text-gray-500">
                    Chunk {doc.metadata.chunk_index + 1} / {doc.metadata.total_chunks}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
