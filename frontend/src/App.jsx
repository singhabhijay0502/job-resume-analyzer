// frontend/src/App.jsx
import React, { useState, useCallback } from 'react'
import axios from 'axios'
import JobInput from './components/JobInput'
import ResumeUploader from './components/ResumeUploader'
import AnalysisResults from './components/AnalysisResults'
import {
  Briefcase, FileText, BarChart3, Loader2, RefreshCw, Sparkles
} from 'lucide-react'

const API_BASE = 'http://127.0.0.1:8000/api'

function App() {

  const [step, setStep] = useState(1)
  const [jobData, setJobData] = useState(null)
  const [resumes, setResumes] = useState([])
  const [analysisResults, setAnalysisResults] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleJobScraped = useCallback((data) => {
    setJobData(data)
    setError('')
    if (resumes.length > 0) {
      setStep(3)
    } else {
      setStep(2)
    }
  }, [resumes])

  const handleResumeUploaded = useCallback((resume) => {
    setResumes((prev) => {
      // FIX 12 — Deduplicate by id (string comparison).
      // The original check worked, but the id from /api/resumes was returned
      // as an integer while upload returned a string, so `r.id === resume.id`
      // silently failed and duplicates accumulated.  Coerce both to string.
      const exists = prev.some((r) => String(r.id) === String(resume.id))
      if (exists) return prev
      return [...prev, { ...resume, id: String(resume.id) }]
    })
    setError('')
  }, [])

  const handleRemoveResume = useCallback(async (resumeId) => {
    try {
      await axios.delete(`${API_BASE}/resumes/${resumeId}`)
      setResumes((prev) => prev.filter((r) => String(r.id) !== String(resumeId)))
    } catch (err) {
      console.error('Failed to delete resume:', err)
      // Still remove from local state so the UI doesn't get stuck
      setResumes((prev) => prev.filter((r) => String(r.id) !== String(resumeId)))
    }
  }, [])

  const handleAnalyze = useCallback(async () => {

    if (!jobData || resumes.length === 0) {
      setError('Please provide a job description and upload at least one resume.')
      return
    }

    setLoading(true)
    setError('')
    setAnalysisResults(null)

    try {

      const formData = new FormData()
      formData.append('job_description', jobData.description)
      formData.append('job_title', jobData.title || '')
      formData.append('job_company', jobData.company || '')
      formData.append('resume_ids', resumes.map((r) => String(r.id)).join(','))

      const response = await axios.post(`${API_BASE}/analyze`, formData)

      if (response.data.success) {
        setAnalysisResults(response.data.data)
        setStep(4)
      }

    } catch (err) {

      const message =
        err.response?.data?.detail ||
        'Analysis failed. Please try again.'

      setError(message)

    } finally {
      setLoading(false)
    }

  }, [jobData, resumes])

  // FIX 13 — handleReset must NOT clear the resumes state.
  // The original reset called /api/clear (which wiped uploaded_resumes on the
  // server) AND cleared resumes in React state.  On the next run the user had
  // to re-upload all PDFs.  Worse, /api/clear left the server dict empty while
  // the DB still had rows, so the second analysis call sent IDs the server
  // couldn't find → "No resumes found" error.
  //
  // Correct behaviour:
  //   - Reset only the JOB and RESULTS state (start a new job search).
  //   - Keep resumes loaded — the user should not re-upload on every search.
  //   - Call /api/clear so the server reloads from DB (see main.py FIX 6).
  const handleReset = useCallback(async () => {

    try {
      await axios.post(`${API_BASE}/clear`)
    } catch (err) {
      console.error('Failed to clear:', err)
    }

    setJobData(null)
    // Do NOT clear resumes — they persist in the DB and the server reloads them.
    setAnalysisResults(null)
    setError('')
    setLoading(false)
    setStep(1)

  }, [])

  // FIX 14 — Full reset (wipes resumes too) is a separate action only
  // accessible from the "Start Over" button, not the normal header Reset.
  const handleFullReset = useCallback(async () => {
    try {
      await axios.post(`${API_BASE}/clear`)
    } catch (err) {
      console.error('Failed to clear:', err)
    }

    setJobData(null)
    setResumes([])
    setAnalysisResults(null)
    setError('')
    setLoading(false)
    setStep(1)
  }, [])

  return (

    <div className="min-h-screen bg-gradient-to-br from-gray-50 via-blue-50/30 to-gray-50">

      {/* Header */}

      <header className="bg-white/80 backdrop-blur-sm border-b border-gray-200 sticky top-0 z-50">

        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">

          <div className="flex items-center justify-between h-16">

            <div className="flex items-center gap-3">

              <div className="w-10 h-10 bg-primary-600 rounded-xl flex items-center justify-center shadow-sm">

                <BarChart3 className="w-6 h-6 text-white" />

              </div>

              <div>

                <h1 className="text-xl font-bold text-gray-900">Resume Analyzer</h1>

                <p className="text-xs text-gray-500">Match your resume to any job</p>

              </div>

            </div>

            {(jobData || resumes.length > 0) && (

              <button

                onClick={handleReset}

                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-red-600 hover:bg-red-50 transition-colors"

              >

                <RefreshCw className="w-3.5 h-3.5" />

                New Job

              </button>

            )}

          </div>

        </div>

      </header>

      {/* Main */}

      <main className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">

        {error && (

          <div className="mb-6 bg-red-50 border border-red-200 rounded-xl p-4">

            <p className="text-sm text-red-800">{error}</p>

          </div>

        )}

        {step === 1 && (

          <JobInput onJobLoaded={handleJobScraped} apiBase={API_BASE} />

        )}

        {step === 2 && (

          <div>

            <ResumeUploader

              resumes={resumes}

              onResumeUploaded={handleResumeUploaded}

              onRemoveResume={handleRemoveResume}

              apiBase={API_BASE}

            />

            <div className="mt-6 flex justify-between">

              <button onClick={() => setStep(1)} className="btn-secondary">

                ← Back to Job

              </button>

              {resumes.length > 0 && (

                <button onClick={() => setStep(3)} className="btn-primary">

                  Continue to Analysis →

                </button>

              )}

            </div>

          </div>

        )}

        {step === 3 && (

          <div className="max-w-2xl mx-auto">

            <div className="card text-center">

              <div className="w-16 h-16 bg-primary-100 rounded-2xl flex items-center justify-center mx-auto mb-4">

                <Sparkles className="w-8 h-8 text-primary-600" />

              </div>

              <h2 className="text-2xl font-bold text-gray-900 mb-2">

                Ready to Analyze

              </h2>

              <p className="text-gray-500 mb-6">

                Compare your {resumes.length} resume{resumes.length !== 1 ? 's' : ''}

              </p>

              <div className="flex justify-center gap-3">

                <button onClick={() => setStep(2)} className="btn-secondary">

                  ← Edit Resumes

                </button>

                <button

                  onClick={handleAnalyze}

                  disabled={loading}

                  className="btn-primary flex items-center gap-2 px-8"

                >

                  {loading ? (

                    <>

                      <Loader2 className="w-5 h-5 animate-spin" />

                      Analyzing...

                    </>

                  ) : (

                    <>

                      <Sparkles className="w-5 h-5" />

                      Run Analysis

                    </>

                  )}

                </button>

              </div>

            </div>

          </div>

        )}

        {step === 4 && analysisResults && (

          <div>

            <AnalysisResults results={analysisResults} />

            <div className="mt-6 flex justify-center gap-3">

              <button onClick={handleReset} className="btn-secondary">

                Analyze Another Job

              </button>

              <button onClick={handleFullReset} className="btn-secondary flex items-center gap-2">

                <RefreshCw className="w-4 h-4" />

                Start Over (clear resumes)

              </button>

            </div>

          </div>

        )}

      </main>

      <footer className="border-t border-gray-200 mt-12 py-6">

        <div className="max-w-6xl mx-auto px-4 text-center">

          <p className="text-sm text-gray-400">

            Job Resume Analyzer • All processing runs locally

          </p>

        </div>

      </footer>

    </div>

  )

}

export default App
