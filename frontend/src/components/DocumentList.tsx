'use client'

import { useEffect, useState } from 'react'
import { FiFile, FiTrash2, FiCheck, FiClock, FiRefreshCw } from 'react-icons/fi'
import axios from 'axios'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface Document {
  id: number
  filename: string
  file_type: string
  file_size: number
  chunk_count: number
  is_processed: boolean
  created_at: string
}

export default function DocumentList() {
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchDocuments = async () => {
    setLoading(true)
    setError('')
    try {
      const response = await axios.get(`${API_URL}/documents/`)
      setDocuments(response.data.documents)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to fetch documents')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDocuments()
  }, [])

  const handleDelete = async (id: number) => {
    if (!confirm('정말로 이 문서를 삭제하시겠습니까?')) return

    try {
      await axios.delete(`${API_URL}/documents/${id}`)
      setDocuments(documents.filter(doc => doc.id !== id))
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to delete document')
    }
  }

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    return (bytes / 1024 / 1024).toFixed(1) + ' MB'
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString('ko-KR')
  }

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow-lg p-8 text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto"></div>
        <p className="mt-4 text-gray-600">문서 목록을 불러오는 중...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded-lg">
        {error}
      </div>
    )
  }

  return (
    <div className="bg-white rounded-lg shadow-lg p-6">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-semibold text-gray-800">
          문서 목록 ({documents.length})
        </h2>
        <button
          onClick={fetchDocuments}
          className="flex items-center gap-2 px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors"
        >
          <FiRefreshCw />
          새로고침
        </button>
      </div>

      {documents.length === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <FiFile className="w-16 h-16 mx-auto mb-4 text-gray-300" />
          <p>업로드된 문서가 없습니다.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {documents.map((doc) => (
            <div
              key={doc.id}
              className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow"
            >
              <div className="flex items-start justify-between">
                <div className="flex items-start gap-3 flex-1">
                  <FiFile className="w-6 h-6 text-blue-500 mt-1" />
                  <div className="flex-1">
                    <h3 className="font-medium text-gray-800 mb-1">
                      {doc.filename}
                    </h3>
                    <div className="flex flex-wrap gap-4 text-sm text-gray-500">
                      <span>크기: {formatFileSize(doc.file_size)}</span>
                      <span>타입: {doc.file_type}</span>
                      <span>청크: {doc.chunk_count}</span>
                    </div>
                    <div className="flex items-center gap-2 mt-2">
                      {doc.is_processed ? (
                        <span className="flex items-center gap-1 text-xs text-green-600 bg-green-100 px-2 py-1 rounded">
                          <FiCheck className="w-3 h-3" />
                          처리 완료
                        </span>
                      ) : (
                        <span className="flex items-center gap-1 text-xs text-yellow-600 bg-yellow-100 px-2 py-1 rounded">
                          <FiClock className="w-3 h-3" />
                          처리 중
                        </span>
                      )}
                      <span className="text-xs text-gray-500">
                        {formatDate(doc.created_at)}
                      </span>
                    </div>
                  </div>
                </div>
                <button
                  onClick={() => handleDelete(doc.id)}
                  className="text-gray-400 hover:text-red-500 transition-colors p-2"
                  title="삭제"
                >
                  <FiTrash2 className="w-5 h-5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
