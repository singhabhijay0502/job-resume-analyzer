import React from "react"

export default function SkillBadge({ skill, type = "default" }) {

  const colors = {
    default: "bg-gray-200 text-gray-800",
    missing: "bg-red-100 text-red-700",
    matched: "bg-green-100 text-green-700"
  }

  const color = colors[type] || colors.default

  return (
    <span
      className={`px-2 py-1 rounded-full text-xs font-medium mr-2 mb-2 inline-block ${color}`}
    >
      {skill}
    </span>
  )
}