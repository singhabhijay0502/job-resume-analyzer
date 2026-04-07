// frontend/src/components/AnalysisResults.jsx
import React, { useState } from 'react'
import SkillBadge from './SkillBadge'
import {
  Trophy, Target, ChevronDown, ChevronUp, Star,
  TrendingUp, AlertTriangle, BarChart3, Layers
} from 'lucide-react'

function ScoreRing({ score, size = 80 }) {
  const radius = (size - 8) / 2
  const circumference = 2 * Math.PI * radius
  const progress = (score / 10) * circumference
  const dashoffset = circumference - progress

  let color = '#ef4444'
  if (score >= 8) color = '#10b981'
  else if (score >= 6) color = '#3b82f6'
  else if (score >= 4) color = '#f59e0b'

  return (
    <div className="score-ring" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="transform -rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#e5e7eb"
          strokeWidth="4"
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth="4"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={dashoffset}
          className="transition-all duration-1000 ease-out"
        />
      </svg>
      <div className="absolute inset-0 flex items-center justify-center">
        <span className="text-xl font-bold" style={{ color }}>{score}</span>
      </div>
    </div>
  )
}

function ScoreBar({ label, value, maxValue = 1 }) {
  const pct = Math.round((value / maxValue) * 100)
  let barColor = 'bg-red-400'
  if (pct >= 70) barColor = 'bg-emerald-400'
  else if (pct >= 50) barColor = 'bg-blue-400'
  else if (pct >= 30) barColor = 'bg-amber-400'

  return (
    <div className="flex items-center gap-3">
      <span className="text-xs text-gray-500 w-28 text-right">{label}</span>
      <div className="flex-1 bg-gray-100 rounded-full h-2 overflow-hidden">
        <div
          className={`h-full rounded-full animate-fill ${barColor}`}
          style={{ '--fill-width': `${pct}%`, width: `${pct}%` }}
        />
      </div>
      <span className="text-xs font-mono text-gray-600 w-10">{pct}%</span>
    </div>
  )
}

function ResumeCard({ analysis, rank, isRecommended }) {
  const [expanded, setExpanded] = useState(isRecommended)

  return (
    <div className={`card ${isRecommended
      ? 'ring-2 ring-primary-500 ring-offset-2'
      : ''}`}
    >
      {/* Header */}
      <div className="flex items-start gap-4">
        {/* Rank */}
        <div className={`w-10 h-10 rounded-xl flex items-center justify-center
          flex-shrink-0 ${rank === 1
            ? 'bg-amber-100 text-amber-700'
            : rank === 2
            ? 'bg-gray-200 text-gray-600'
            : 'bg-orange-100 text-orange-700'
          }`}
        >
          {rank === 1 ? (
            <Trophy className="w-5 h-5" />
          ) : (
            <span className="font-bold text-sm">#{rank}</span>
          )}
        </div>

        {/* Info */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <h3 className="text-lg font-bold text-gray-900">
              {analysis.resume_label}
            </h3>
            {isRecommended && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5
                bg-primary-100 text-primary-700 text-xs font-semibold rounded-full">
                <Star className="w-3 h-3" />
                Recommended
              </span>
            )}
          </div>
          <p className="text-sm text-gray-500">{analysis.filename}</p>
        </div>

        {/* Score */}
        <div className="flex-shrink-0">
          <ScoreRing score={analysis.match_score} />
        </div>
      </div>

      {/* Explanation */}
      <div className="mt-4 bg-gray-50 rounded-lg p-4">
        <p className="text-sm text-gray-700 leading-relaxed">
          {analysis.explanation}
        </p>
      </div>

      {/* Score Breakdown */}
      {analysis.scores_breakdown && (
        <div className="mt-4 space-y-2">
          <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wider">
            Score Breakdown
          </h4>
          <ScoreBar label="Skills Match" value={analysis.scores_breakdown.skill_score} />
          <ScoreBar label="Content Fit" value={analysis.scores_breakdown.text_similarity} />
          <ScoreBar label="Keywords" value={analysis.scores_breakdown.keyword_score} />
          <ScoreBar label="Experience" value={analysis.scores_breakdown.experience_score} />
          <ScoreBar label="Education" value={analysis.scores_breakdown.education_score} />
        </div>
      )}

      {/* Toggle Details */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="mt-4 flex items-center gap-1 text-sm text-primary-600
          hover:text-primary-700 font-medium"
      >
        {expanded ? (
          <>
            <ChevronUp className="w-4 h-4" />
            Hide Details
          </>
        ) : (
          <>
            <ChevronDown className="w-4 h-4" />
            Show Details
          </>
        )}
      </button>

      {/* Expanded Details */}
      {expanded && (
        <div className="mt-4 space-y-4 border-t border-gray-100 pt-4">
          {/* Matched Skills */}
          {analysis.skills_matched.length > 0 && (
            <div>
              <h4 className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-2">
                <TrendingUp className="w-4 h-4 text-emerald-500" />
                Matched Skills ({analysis.skills_matched.length})
              </h4>
              <div className="flex flex-wrap gap-1.5">
                {analysis.skills_matched.map((skill) => (
                  <SkillBadge key={skill} skill={skill} matched={true} />
                ))}
              </div>
            </div>
          )}

          {/* Missing Skills */}
          {analysis.skills_missing.length > 0 && (
            <div>
              <h4 className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-red-500" />
                Missing Skills ({analysis.skills_missing.length})
              </h4>
              <div className="flex flex-wrap gap-1.5">
                {analysis.skills_missing.map((skill) => (
                  <SkillBadge key={skill} skill={skill} matched={false} />
                ))}
              </div>
            </div>
          )}

          {/* Experience Matches */}
          {analysis.experience_match && analysis.experience_match.length > 0 && (
            <div>
              <h4 className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-2">
                <Target className="w-4 h-4 text-blue-500" />
                Requirements Addressed ({analysis.experience_match.length})
              </h4>
              <ul className="space-y-1">
                {analysis.experience_match.map((match, i) => (
                  <li key={i} className="text-sm text-gray-600 flex items-start gap-2">
                    <span className="text-emerald-500 mt-1">✓</span>
                    {match}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function AnalysisResults({ results }) {
  return (
    <div>
      {/* Header */}
      <div className="text-center mb-8">
        <h2 className="text-3xl font-bold text-gray-900 mb-2">
          Analysis Results
        </h2>
        <p className="text-gray-500">
          {results.job_title}
          {results.job_company !== 'Unknown Company'
            ? ` at ${results.job_company}`
            : ''
          }
        </p>
      </div>

      {/* Recommendation Banner */}
      <div className="card bg-gradient-to-r from-primary-50 to-blue-50
        border-primary-200 mb-6">
        <div className="flex items-start gap-4">
          <div className="w-12 h-12 bg-primary-100 rounded-xl flex items-center
            justify-center flex-shrink-0">
            <Trophy className="w-6 h-6 text-primary-600" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-gray-900 mb-1">
              Recommendation: Use your {results.recommended_resume} resume
            </h3>
            <p className="text-sm text-gray-600">
              {results.recommendation_reason}
            </p>
          </div>
          <div className="flex-shrink-0">
            <ScoreRing score={results.recommended_score} size={64} />
          </div>
        </div>
      </div>

      {/* Job Skills Overview */}
      {results.job_skills_extracted && results.job_skills_extracted.length > 0 && (
        <div className="card mb-6">
          <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
            <Layers className="w-4 h-4 text-gray-400" />
            Skills Required by Job ({results.job_skills_extracted.length})
          </h3>

          {results.job_skills_categorized && (
            <div className="space-y-3">
              {Object.entries(results.job_skills_categorized).map(([category, skills]) => (
                <div key={category}>
                  <p className="text-xs font-medium text-gray-500 mb-1">{category}</p>
                  <div className="flex flex-wrap gap-1">
                    {skills.map((skill) => (
                      <span key={skill} className="badge-blue">{skill}</span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Individual Resume Analyses */}
      <div className="space-y-4">
        <h3 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
          <BarChart3 className="w-5 h-5 text-gray-400" />
          Resume Comparison ({results.all_analyses.length} resumes)
        </h3>

        {results.all_analyses.map((analysis, index) => (
          <ResumeCard
            key={analysis.filename}
            analysis={analysis}
            rank={index + 1}
            isRecommended={analysis.resume_label === results.recommended_resume}
          />
        ))}
      </div>
    </div>
  )
}

export default AnalysisResults