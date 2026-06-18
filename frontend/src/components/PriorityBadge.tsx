const PRIORITY_CONFIG: Record<string, { label: string; color: string }> = {
  P1_CRITIQUE: { label: 'P1 CRITIQUE', color: 'bg-red-100 text-red-800 border border-red-300 font-bold' },
  P2_URGENT:   { label: 'P2 URGENT',   color: 'bg-orange-100 text-orange-800 border border-orange-300 font-semibold' },
  P3_NORMAL:   { label: 'P3 NORMAL',   color: 'bg-green-100 text-green-800 border border-green-300' },
  P4_FAIBLE:   { label: 'P4 FAIBLE',   color: 'bg-slate-100 text-slate-600 border border-slate-300' },
}

export default function PriorityBadge({ priority }: { priority: string }) {
  const cfg = PRIORITY_CONFIG[priority] ?? { label: priority, color: 'bg-gray-100 text-gray-600' }
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs ${cfg.color}`}>
      {cfg.label}
    </span>
  )
}
