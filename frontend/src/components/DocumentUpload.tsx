'use client'

import { useState } from 'react'
import { FiUpload, FiFile, FiCheck, FiX } from 'react-icons/fi'
import axios from 'axios'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface DocumentUploadProps {
  onUploadSuccess?: () => void
}

export default function DocumentUpload({ onUploadSuccess }: DocumentUploadProps) {
  const [files, setFiles] = useState<File[]>([])
  const [uploading, setUploading] = useState(false)
  const [success, setSuccess] = useState(false)
  const [error, setError] = useState('')
  const [isDragging, setIsDragging] = useState(false)
  const [uploadProgress, setUploadProgress] = useState<{ [key: string]: boolean }>({})

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFiles = Array.from(e.target.files || [])
    if (selectedFiles.length > 0) {
      setFiles(prev => [...prev, ...selectedFiles])
      setSuccess(false)
      setError('')
    }
  }

  const handleDragOver = (e: React.DragEvent<HTMLLabelElement>) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragging(true)
  }

  const handleDragLeave = (e: React.DragEvent<HTMLLabelElement>) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragging(false)
  }

  const handleDrop = (e: React.DragEvent<HTMLLabelElement>) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragging(false)

    const droppedFiles = Array.from(e.dataTransfer.files || [])
    if (droppedFiles.length > 0) {
      // Filter valid files
      const validFiles = droppedFiles.filter(file => {
        const fileName = file.name.toLowerCase()
        return fileName.endsWith('.pdf') || fileName.endsWith('.docx') || fileName.endsWith('.txt')
      })

      if (validFiles.length > 0) {
        setFiles(prev => [...prev, ...validFiles])
        setSuccess(false)
        setError('')
      }

      if (validFiles.length < droppedFiles.length) {
        setError('일부 파일은 지원되지 않는 형식입니다. PDF, DOCX, TXT 파일만 업로드 가능합니다.')
      }
    }
  }

  const removeFile = (index: number) => {
    setFiles(prev => prev.filter((_, i) => i !== index))
  }

  const handleUpload = async () => {
    if (files.length === 0) return

    setUploading(true)
    setError('')
    setSuccess(false)

    const progress: { [key: string]: boolean } = {}
    files.forEach(file => {
      progress[file.name] = false
    })
    setUploadProgress(progress)

    let successCount = 0
    let failCount = 0

    // Upload files sequentially
    for (const file of files) {
      const formData = new FormData()
      formData.append('file', file)

      try {
        await axios.post(`${API_URL}/documents/upload`, formData, {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
        })
        setUploadProgress(prev => ({ ...prev, [file.name]: true }))
        successCount++
      } catch (err: any) {
        failCount++
        console.error(`Failed to upload ${file.name}:`, err)
      }
    }

    setUploading(false)

    if (successCount > 0) {
      setSuccess(true)
      setFiles([])
      setUploadProgress({})

      // Reset file input
      const fileInput = document.getElementById('file-input') as HTMLInputElement
      if (fileInput) fileInput.value = ''

      // Call success callback
      if (onUploadSuccess) {
        onUploadSuccess()
      }
    }

    if (failCount > 0) {
      setError(`${failCount}개 파일 업로드 실패. ${successCount}개 파일 업로드 성공.`)
    }
  }

  return (
    <div className="bg-white rounded-lg shadow-lg p-8">
      <h2 className="text-2xl font-semibold text-gray-800 mb-6">
        문서 업로드
      </h2>

      {/* File Input */}
      <div className="mb-6">
        <label
          htmlFor="file-input"
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          className={`flex flex-col items-center justify-center w-full h-64 border-2 border-dashed rounded-lg cursor-pointer transition-colors ${
            isDragging
              ? 'border-blue-500 bg-blue-50'
              : 'border-gray-300 hover:border-blue-500'
          }`}
        >
          <div className="flex flex-col items-center justify-center pt-5 pb-6">
            <FiUpload className={`w-12 h-12 mb-3 ${isDragging ? 'text-blue-500' : 'text-gray-400'}`} />
            <p className="mb-2 text-sm text-gray-500">
              <span className="font-semibold">클릭하여 업로드</span> 또는 드래그 앤 드롭
            </p>
            <p className="text-xs text-gray-500">
              PDF, DOCX, TXT 파일 지원
            </p>
          </div>
          <input
            id="file-input"
            type="file"
            className="hidden"
            accept=".pdf,.docx,.txt"
            onChange={handleFileChange}
            multiple
          />
        </label>
      </div>

      {/* Selected Files */}
      {files.length > 0 && (
        <div className="mb-6 space-y-2">
          <p className="text-sm font-medium text-gray-700 mb-2">
            선택된 파일 ({files.length}개)
          </p>
          {files.map((file, index) => (
            <div key={`${file.name}-${index}`} className="p-3 bg-gray-50 rounded-lg flex items-center justify-between">
              <div className="flex items-center gap-3">
                <FiFile className="text-blue-500 w-5 h-5" />
                <div>
                  <p className="font-medium text-gray-800 text-sm">{file.name}</p>
                  <p className="text-xs text-gray-500">
                    {(file.size / 1024 / 1024).toFixed(2)} MB
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {uploading && uploadProgress[file.name] && (
                  <FiCheck className="w-5 h-5 text-green-500" />
                )}
                {!uploading && (
                  <button
                    onClick={() => removeFile(index)}
                    className="text-gray-400 hover:text-red-500"
                  >
                    <FiX className="w-5 h-5" />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Upload Button */}
      <button
        onClick={handleUpload}
        disabled={files.length === 0 || uploading}
        className="w-full px-6 py-3 bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
      >
        {uploading ? (
          <>
            <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
            업로드 중... ({Object.values(uploadProgress).filter(Boolean).length}/{files.length})
          </>
        ) : (
          <>
            <FiUpload />
            {files.length > 0 ? `${files.length}개 파일 업로드` : '업로드'}
          </>
        )}
      </button>

      {/* Success Message */}
      {success && (
        <div className="mt-4 p-4 bg-green-100 border border-green-400 text-green-700 rounded-lg flex items-center gap-2">
          <FiCheck className="w-5 h-5" />
          문서가 성공적으로 업로드되었습니다. 백그라운드에서 처리 중입니다.
        </div>
      )}

      {/* Error Message */}
      {error && (
        <div className="mt-4 p-4 bg-red-100 border border-red-400 text-red-700 rounded-lg">
          {error}
        </div>
      )}
    </div>
  )
}
