// frontend/src/components/ResumeUploader.jsx

import React, { useState, useRef, useEffect } from 'react'
import axios from 'axios'
import {
  Upload, FileText, Trash2, Loader2, CheckCircle2, AlertCircle, X
} from 'lucide-react'

function ResumeUploader({ resumes, onResumeUploaded, onRemoveResume, apiBase }) {

  // FIX 15 — useEffect dependency array was empty ([]).
  //
  // The original effect ran once on mount and fetched /api/resumes, but
  // `onResumeUploaded` was not in the dep array.  This is a lint/stale-
  // closure issue that becomes a real bug here:
  //
  //   1. The effect fires, calls onResumeUploaded for each DB resume.
  //   2. App.jsx's handleResumeUploaded deduplicates by id — BUT the id from
  //      /api/resumes was returned as an integer (r.id) while uploaded resumes
  //      stored ids as strings.  String("1") !== 1, so every page visit
  //      doubled the resume list.
  //
  // Fix: add `apiBase` to the dep array (the only stable external value used
  // inside).  `onResumeUploaded` is wrapped in useCallback in App.jsx so it
  // is referentially stable — safe to include too.
  //
  // FIX 16 — The effect also ran on EVERY render when ResumeUploader was
  // shown at step 2.  Because the dep array was [], it only ran once —
  // but if the component unmounted and remounted (navigating back to step 2),
  // it ran again, fetching and re-adding all DB resumes.  The dedup in
  // App.jsx catches this now (after FIX 12), but it is cleaner to use a
  // ref flag so the fetch only happens once per component lifetime.
  const fetchedRef = useRef(false)

  useEffect(() => {
    if (fetchedRef.current) return
    fetchedRef.current = true

    fetch(`${apiBase}/resumes`)
      .then(res => res.json())
      .then(data => {
        if (data.success && Array.isArray(data.data)) {
          data.data.forEach(r => {
            // Normalise id to string before handing to parent
            onResumeUploaded({ ...r, id: String(r.id) })
          })
        }
      })
      .catch(err => console.error('Failed to load resumes from DB:', err))
  }, [apiBase, onResumeUploaded])

  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [dragOver, setDragOver] = useState(false)
  const [customLabel, setCustomLabel] = useState('')
  const fileInputRef = useRef(null)

  const handleFileSelect = async (files) => {
    const pdfFiles = Array.from(files).filter(
      (f) => f.type === 'application/pdf' || f.name.toLowerCase().endsWith('.pdf')
    )

    if (pdfFiles.length === 0) {
      setError('Please select PDF files only.')
      return
    }

    setError('')
    setUploading(true)

    for (const file of pdfFiles) {
      try {
        const formData = new FormData()
        formData.append('file', file)
        if (customLabel) {
          formData.append('label', customLabel)
        }

        const response = await axios.post(`${apiBase}/upload-resume`, formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })

        if (response.data.success) {
          // Normalise id to string
          onResumeUploaded({
            ...response.data.data,
            id: String(response.data.data.id),
          })
        }
      } catch (err) {
        const message = err.response?.data?.detail ||
          `Failed to upload ${file.name}`
        setError(message)
      }
    }

    setUploading(false)
    setCustomLabel('')
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setDragOver(false)
    handleFileSelect(e.dataTransfer.files)
  }

  const handleDragOver = (e) => {
    e.preventDefault()
    setDragOver(true)
  }

  const handleDragLeave = (e) => {
    e.preventDefault()
    setDragOver(false)
  }

  return (
    <div className="max-w-3xl mx-auto">
      <div className="text-center mb-8">
        <h2 className="text-3xl font-bold text-gray-900 mb-2">
          Upload Resumes
        </h2>
        <p className="text-gray-500">
          Upload your resume PDFs to compare against the job posting
        </p>
      </div>

      {/* Upload Area */}
      <div className="card mb-6">
        {/* Optional label */}
        <div className="mb-4">
          <label className="block text-sm font-semibold text-gray-700 mb-1">
            Resume Label (optional — auto-detected if blank)
          </label>
          <input
            type="text"
            value={customLabel}
            onChange={(e) => setCustomLabel(e.target.value)}
            placeholder="e.g., Business Analyst, PMO, IT Infrastructure Manager"
            className="input-field"
          />
        </div>

        {/* Drop Zone */}
        <div
          onDrop={handleDrop}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onClick={() => fileInputRef.current?.click()}
          className={`border-2 border-dashed rounded-xl p-10 text-center
            cursor-pointer transition-all duration-200
            ${dragOver
              ? 'border-primary-400 bg-primary-50'
              : 'border-gray-300 hover:border-primary-300 hover:bg-gray-50'
            }
            ${uploading ? 'opacity-50 pointer-events-none' : ''}`}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf"
            multiple
            className="hidden"
            onChange={(e) => handleFileSelect(e.target.files)}
          />

          {uploading ? (
            <div className="flex flex-col items-center">
              <Loader2 className="w-10 h-10 text-primary-500 animate-spin mb-3" />
              <p className="text-sm text-gray-600">Processing resume...</p>
            </div>
          ) : (
            <div className="flex flex-col items-center">
              <Upload className="w-10 h-10 text-gray-400 mb-3" />
              <p className="text-sm font-medium text-gray-700 mb-1">
                Drop PDF files here or click to browse
              </p>
              <p className="text-xs text-gray-400">
                Supports multiple files • Max 10MB each
              </p>
            </div>
          )}
        </div>

        {/* Error */}
        {error && (
          <div className="mt-3 flex items-center gap-2 text-sm text-red-600">
            <AlertCircle className="w-4 h-4" />
            {error}
            <button onClick={() => setError('')}>
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        )}
      </div>

      {/* Uploaded Resumes List */}
      {resumes.length > 0 && (
        <div>
          <h3 className="text-lg font-semibold text-gray-900 mb-3">
            Uploaded Resumes ({resumes.length})
          </h3>
          <div className="space-y-3">
            {resumes.map((resume) => (
              <div
                key={resume.id}
                className="card flex items-start gap-4 group"
              >
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center
                  justify-center flex-shrink-0">
                  <FileText className="w-5 h-5 text-blue-600" />
                </div>

                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <h4 className="text-sm font-semibold text-gray-900 truncate">
                      {resume.label}
                    </h4>
                    <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0" />
                  </div>
                  <p className="text-xs text-gray-500 truncate mb-2">
                    {resume.filename}
                  </p>

                  {resume.skills_found && resume.skills_found.length > 0 && (
                    <div className="flex flex-wrap gap-1">
                      {resume.skills_found.slice(0, 12).map((skill) => (
                        <span key={skill} className="badge-gray text-[10px]">
                          {skill}
                        </span>
                      ))}
                      {resume.skills_found.length > 12 && (
                        <span className="badge-gray text-[10px]">
                          +{resume.skills_found.length - 12} more
                        </span>
                      )}
                    </div>
                  )}
                </div>

                <button
                  onClick={() => onRemoveResume(resume.id)}
                  className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50
                    rounded-lg transition-colors opacity-0 group-hover:opacity-100"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default ResumeUploader
