function getColor(score: number) {
  if (score >= 80) return '#ef4444'
  if (score >= 55) return '#f97316'
  if (score >= 30) return '#22c55e'
  return '#64748b'
}

export default function ScoreGauge({ score }: { score: number }) {
  const r = 44
  const cx = 60
  const cy = 60
  const circumference = Math.PI * r
  const progress = (score / 100) * circumference
  const color = getColor(score)

  return (
    <div className="flex flex-col items-center">
      <svg width="120" height="70" viewBox="0 0 120 70">
        <path
          d={`M ${cx - r},${cy} A ${r},${r} 0 0,1 ${cx + r},${cy}`}
          fill="none"
          stroke="#e2e8f0"
          strokeWidth="10"
          strokeLinecap="round"
        />
        <path
          d={`M ${cx - r},${cy} A ${r},${r} 0 0,1 ${cx + r},${cy}`}
          fill="none"
          stroke={color}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={`${progress} ${circumference}`}
          style={{ transition: 'stroke-dasharray 0.6s ease' }}
        />
        <text x={cx} y={cy - 4} textAnchor="middle" fontSize="20" fontWeight="700" fill={color}>
          {Math.round(score)}
        </text>
        <text x={cx} y={cy + 10} textAnchor="middle" fontSize="9" fill="#94a3b8">
          /100
        </text>
      </svg>
    </div>
  )
}
