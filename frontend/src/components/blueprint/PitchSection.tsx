/** Pitch Narrative section renderer */
import React, { useState } from 'react'
import { ChevronDown, ChevronUp, Presentation } from 'lucide-react'
import { Card, SectionHeading } from '@/components/ui/Primitives'
import XAIPanel from '@/components/XAIPanel'
import type { AgentOutput } from '@/types'

interface Props { output: AgentOutput }

interface Slide {
  slide_number: number
  title: string
  narrative: string
  talking_points: string[]
  source_agents: string[]
}

function SlideCard({ slide, isOpen, toggle }: { slide: Slide; isOpen: boolean; toggle: () => void }) {
  return (
    <div className="border border-border dark:border-slate-700/60 rounded-md overflow-hidden bg-white dark:bg-slate-800">
      <button
        onClick={toggle}
        className="w-full flex items-center gap-3 px-4 py-3 bg-surface dark:bg-slate-800/60 hover:bg-gray-50 dark:hover:bg-slate-700/40 transition-colors text-left"
      >
        <span className="flex-shrink-0 w-7 h-7 rounded-full bg-brand-500 text-white text-xs font-bold flex items-center justify-center">
          {slide.slide_number}
        </span>
        <span className="flex-1 text-sm font-medium text-gray-900 dark:text-slate-100">{slide.title}</span>
        {isOpen ? <ChevronUp size={14} className="text-muted dark:text-slate-400" /> : <ChevronDown size={14} className="text-muted dark:text-slate-400" />}
      </button>
      {isOpen && (
        <div className="px-4 py-3 bg-white dark:bg-slate-800/40 border-t border-border dark:border-slate-700/60">
          <p className="text-sm text-gray-700 dark:text-slate-300 leading-relaxed mb-3">{slide.narrative}</p>
          {slide.talking_points?.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-gray-500 dark:text-slate-400 mb-1.5">Talking Points</p>
              <ul className="space-y-1">
                {slide.talking_points.map((tp, i) => (
                  <li key={i} className="text-xs text-gray-700 dark:text-slate-300 flex gap-1.5">
                    <span className="text-brand-500">→</span> {tp}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {slide.source_agents?.length > 0 && (
            <p className="text-xs text-muted dark:text-slate-400 mt-2">Sources: {slide.source_agents.join(', ')}</p>
          )}
        </div>
      )}
    </div>
  )
}

export default function PitchSection({ output }: Props) {
  const c = output.content as Record<string, unknown>
  const slides = (c.pitch_slides as Slide[]) ?? []
  const [openSlide, setOpenSlide] = useState<number>(1)

  return (
    <div className="space-y-5">
      {/* One-liner */}
      {!!c.one_liner && (
        <Card className="bg-brand-50 dark:bg-brand-500/10 border-brand-200 dark:border-brand-500/30">
          <div className="flex items-start gap-3">
            <Presentation size={20} className="text-brand-500 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-xs text-brand-600 dark:text-brand-400 font-semibold mb-1">Company One-Liner</p>
              <p className="text-base font-bold text-brand-900 dark:text-brand-300">{c.one_liner as string}</p>
              {!!c.tagline && <p className="text-sm text-brand-600 dark:text-brand-400 mt-1 italic">"{c.tagline as string}"</p>}
            </div>
          </div>
        </Card>
      )}

      {/* Executive summary */}
      {!!c.executive_summary && (
        <Card>
          <SectionHeading>Executive Summary</SectionHeading>
          <p className="text-sm text-gray-700 dark:text-slate-300 leading-relaxed whitespace-pre-line">{c.executive_summary as string}</p>
        </Card>
      )}

      {/* Slides accordion */}
      {slides.length > 0 && (
        <Card>
          <SectionHeading>10-Slide Pitch Deck</SectionHeading>
          <div className="space-y-2">
            {slides.map((slide) => (
              <SlideCard
                key={slide.slide_number}
                slide={slide}
                isOpen={openSlide === slide.slide_number}
                toggle={() => setOpenSlide((prev) => prev === slide.slide_number ? 0 : slide.slide_number)}
              />
            ))}
          </div>
        </Card>
      )}

      <XAIPanel xai={output.xai_metadata} />
    </div>
  )
}
