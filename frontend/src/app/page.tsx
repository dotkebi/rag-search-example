'use client'

import { useState } from 'react'
import SearchInterface from '@/components/SearchInterface'
import DocumentUpload from '@/components/DocumentUpload'
import DocumentList from '@/components/DocumentList'
import { FiSearch, FiUpload, FiList } from 'react-icons/fi'

export default function Home() {
  const [activeTab, setActiveTab] = useState<'search' | 'upload' | 'documents'>('search')
  const [refreshDocs, setRefreshDocs] = useState(0)

  const handleUploadSuccess = () => {
    setRefreshDocs(prev => prev + 1)
    setActiveTab('documents')
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-800 mb-2">
            RAG Search System
          </h1>
          <p className="text-gray-600">
            Powered by Ollama, Qdrant, and PostgreSQL
          </p>
        </div>

        {/* Tabs */}
        <div className="flex justify-center mb-8">
          <div className="bg-white rounded-lg shadow-md p-1 inline-flex">
            <button
              onClick={() => setActiveTab('search')}
              className={`flex items-center gap-2 px-6 py-3 rounded-md transition-all ${
                activeTab === 'search'
                  ? 'bg-blue-500 text-white'
                  : 'text-gray-600 hover:bg-gray-100'
              }`}
            >
              <FiSearch />
              Search
            </button>
            <button
              onClick={() => setActiveTab('upload')}
              className={`flex items-center gap-2 px-6 py-3 rounded-md transition-all ${
                activeTab === 'upload'
                  ? 'bg-blue-500 text-white'
                  : 'text-gray-600 hover:bg-gray-100'
              }`}
            >
              <FiUpload />
              Upload
            </button>
            <button
              onClick={() => setActiveTab('documents')}
              className={`flex items-center gap-2 px-6 py-3 rounded-md transition-all ${
                activeTab === 'documents'
                  ? 'bg-blue-500 text-white'
                  : 'text-gray-600 hover:bg-gray-100'
              }`}
            >
              <FiList />
              Documents
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="max-w-6xl mx-auto">
          {activeTab === 'search' && <SearchInterface />}
          {activeTab === 'upload' && <DocumentUpload onUploadSuccess={handleUploadSuccess} />}
          {activeTab === 'documents' && <DocumentList key={refreshDocs} />}
        </div>
      </div>
    </main>
  )
}
