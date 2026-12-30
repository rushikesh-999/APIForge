import { ChartNoAxesCombined } from 'lucide-react'

export const badgeTone = { fill: 'var(--muted)', fontSize: 11 }

export function ChartEmpty({ text }: { text: string }) {
  return <div className="chart-empty"><ChartNoAxesCombined size={24} /><span>{text}</span></div>
}
