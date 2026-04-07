// frontend/src/components/JobInput.jsx
import React, { useState } from 'react'
import axios from 'axios'
import { Link2, FileText, Loader2, CheckCircle2, AlertCircle } from 'lucide-react'

function JobInput({ onJobLoaded, apiBase }) {
  const [mode, setMode] = useState('url') // 'url' or 'paste'
  const [url, setUrl] = useState('')
  const [pastedText, setPastedText] = useState('')
  const [title, setTitle] = useState('')
  const [company, setCompany] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [preview, setPreview] = useState(null)

  const handleScrapeURL = async () => {
    if (!url.trim()) {
      setError('Please enter a URL.')
      return
    }

    setLoading(true)
    setError('')
    setPreview(null)

    try {
      const formData = new FormData()
      formData.append('url', url.trim())

      const response = await axios.post(`${apiBase}/scrape-job`, formData)

      if (response.data.success) {
        setPreview(response.data.data)
      }
    } catch (err) {
      const message = err.response?.data?.detail || 'Failed to scrape the URL.'
      setError(message)
    } finally {
      setLoading(false)
    }
  }

  const handlePasteSubmit = async () => {
    if (!pastedText.trim() || pastedText.trim().length < 30) {
      setError('Please paste a complete job description (at least 30 characters).')
      return
    }

    setLoading(true)
    setError('')

    try {
      const formData = new FormData()
      formData.append('text', pastedText.trim())
      formData.append('title', title.trim())
      formData.append('company', company.trim())

      const response = await axios.post(`${apiBase}/parse-job-text`, formData)

      if (response.data.success) {
        setPreview(response.data.data)
      }
    } catch (err) {
      const message = err.response?.data?.detail || 'Failed to parse job description.'
      setError(message)
    } finally {
      setLoading(false)
    }
  }

  const handleConfirm = () => {
    if (preview) {
      onJobLoaded(preview)
    }
  }

  return (
    <div className="max-w-3xl mx-auto">
      <div className="text-center mb-8">
        <h2 className="text-3xl font-bold text-gray-900 mb-2">
          Add Job Posting
        </h2>
        <p className="text-gray-500">
          Paste a URL or enter the job description manually
        </p>
      </div>

      {/* Mode Toggle */}
      <div className="flex justify-center mb-6">
        <div className="inline-flex bg-gray-100 rounded-lg p-1">
          <button
            onClick={() => { setMode('url'); setError(''); setPreview(null); }}
            className={`flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium
              transition-all ${mode === 'url'
                ? 'bg-white text-gray-900 shadow-sm'
                : 'text-gray-500 hover:text-gray-700'
              }`}
          >
            <Link2 className="w-4 h-4" />
            From URL
          </button>
          <button
            onClick={() => { setMode('paste'); setError(''); setPreview(null); }}
            className={`flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium
              transition-all ${mode === 'paste'
                ? 'bg-white text-gray-900 shadow-sm'
                : 'text-gray-500 hover:text-gray-700'
              }`}
          >
            <FileText className="w-4 h-4" />
            Paste Text
          </button>
        </div>
      </div>

      {/* URL Mode */}
      {mode === 'url' && !preview && (
        <div className="card">
          <label className="block text-sm font-semibold text-gray-700 mb-2">
            Job Posting URL
          </label>
          <div className="flex gap-3">
            <input
              type="url"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://www.linkedin.com/jobs/view/..."
              className="input-field flex-1"
              onKeyDown={(e) => e.key === 'Enter' && handleScrapeURL()}
            />
            <button
              onClick={handleScrapeURL}
              disabled={loading}
              className="btn-primary flex items-center gap-2 whitespace-nowrap"
            >
              {loading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Link2 className="w-4 h-4" />
              )}
              {loading ? 'Scraping...' : 'Scrape'}
            </button>
          </div>
          <p className="mt-2 text-xs text-gray-400">
            Supports LinkedIn, Indeed, Greenhouse, Lever, and most job boards.
            Some sites with heavy JavaScript may not work — use paste mode instead.
          </p>
        </div>
      )}

      {/* Paste Mode */}
      {mode === 'paste' && !preview && (
        <div className="card">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-4">
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-1">
                Job Title (optional)
              </label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Senior Business Analyst"
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-1">
                Company (optional)
              </label>
              <input
                type="text"
                value={company}
                onChange={(e) => setCompany(e.target.value)}
                placeholder="e.g., Acme Corp"
                className="input-field"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">
              Job Description *
            </label>
            <textarea
              value={pastedText}
              onChange={(e) => setPastedText(e.target.value)}
              placeholder="Paste the full job description here..."
              className="input-field min-h-[250px] resize-y font-mono text-sm"
            />
            <div className="flex justify-between items-center mt-2">
              <p className="text-xs text-gray-400">
                {pastedText.length} characters
              </p>
              <button
                onClick={handlePasteSubmit}
                disabled={loading || pastedText.length < 30}
                className="btn-primary flex items-center gap-2"
              >
                {loading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <CheckCircle2 className="w-4 h-4" />
                )}
                {loading ? 'Processing...' : 'Load Job'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="mt-4 bg-red-50 border border-red-200 rounded-lg p-4
          flex items-start gap-3">
          <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-sm text-red-800">{error}</p>
            {mode === 'url' && (
              <button
                onClick={() => { setMode('paste'); setError(''); }}
                className="text-sm text-red-600 underline mt-1 hover:text-red-700"
              >
                Try pasting the description manually →
              </button>
            )}
          </div>
        </div>
      )}

      {/* Preview */}
      {preview && (
        <div className="card mt-4">
          <div className="flex items-start justify-between mb-4">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <CheckCircle2 className="w-5 h-5 text-emerald-500" />
                <span className="text-sm font-medium text-emerald-700">
                  Job description loaded
                </span>
              </div>
              <h3 className="text-lg font-bold text-gray-900">{preview.title}</h3>
              {preview.company && (
                <p className="text-sm text-gray-500">{preview.company}</p>
              )}
            </div>
          </div>

          <div className="bg-gray-50 rounded-lg p-4 mb-4 max-h-60 overflow-y-auto">
            <pre className="text-sm text-gray-700 whitespace-pre-wrap font-sans">
              {preview.description}
            </pre>
          </div>

          {preview.detected_skills && preview.detected_skills.length > 0 && (
            <div className="mb-4">
              <p className="text-sm font-semibold text-gray-700 mb-2">
                Detected Skills ({preview.detected_skills.length}):
              </p>
              <div className="flex flex-wrap gap-1.5">
                {preview.detected_skills.slice(0, 30).map((skill) => (
                  <span key={skill} className="badge-blue">{skill}</span>
                ))}
              </div>
            </div>
          )}

          <div className="flex justify-end gap-3">
            <button
              onClick={() => setPreview(null)}
              className="btn-secondary"
            >
              Edit
            </button>
            <button
              onClick={handleConfirm}
              className="btn-primary flex items-center gap-2"
            >
              <CheckCircle2 className="w-4 h-4" />
              Use This Job
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

export default JobInput