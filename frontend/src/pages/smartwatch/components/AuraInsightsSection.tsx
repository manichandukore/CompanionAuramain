import React from 'react';
import { Bot, Sparkles, MessageSquare, ArrowRight, ShieldCheck } from 'lucide-react';
import { useAuraStore } from '../../../store/auraStore';

interface AuraInsightsSectionProps {
  observations: string[];
}

export const AuraInsightsSection: React.FC<AuraInsightsSectionProps> = ({ observations }) => {
  const { openAura } = useAuraStore();

  const handleAskAura = () => {
    // Opens the existing global floating assistant and pre-fills context
    openAura(
      'Can you summarize my smartwatch health readings today? (Heart rate: 76 BPM, SpO2: 98%, Steps: 6,245, Sleep: 7h 25m)'
    );
  };

  return (
    <div className="bg-white rounded-2xl border border-[#DCE4EC] p-5 sm:p-6 shadow-xs">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-[#DCE4EC]">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#EFF5FB] text-[#285F9C] flex items-center justify-center shrink-0">
            <Bot className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-lg font-bold text-[#24364B]">Aura Wellness Insights</h3>
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-[#EFF5FB] text-[#285F9C]">
                <Sparkles className="w-3 h-3 text-[#285F9C]" />
                Clinical Assistant
              </span>
            </div>
            <p className="text-xs text-[#526274]">
              Supportive wellness patterns observed from your continuous wearable vitals.
            </p>
          </div>
        </div>

        {/* Ask Aura CTA Button */}
        <button
          type="button"
          onClick={handleAskAura}
          className="min-h-[44px] px-5 py-2.5 rounded-xl bg-[#285F9C] hover:bg-[#1E4B7E] text-white font-semibold text-sm flex items-center justify-center gap-2 shadow-xs transition-colors shrink-0 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#285F9C]"
          aria-label="Open Aura assistant to discuss smartwatch readings"
        >
          <MessageSquare className="w-4 h-4" />
          <span>Ask Aura</span>
          <ArrowRight className="w-4 h-4 ml-0.5" />
        </button>
      </div>

      {/* Observations List */}
      <div className="my-5 grid grid-cols-1 md:grid-cols-3 gap-3.5">
        {observations.map((obs, index) => (
          <div
            key={index}
            className="p-4 rounded-xl border border-[#DCE4EC] bg-[#F7F9FC] flex items-start gap-3 transition-colors hover:border-[#285F9C]/30"
          >
            <div className="w-6 h-6 rounded-full bg-[#EFF5FB] text-[#285F9C] flex items-center justify-center font-bold text-xs shrink-0 mt-0.5">
              {index + 1}
            </div>
            <p className="text-xs sm:text-sm font-medium text-[#24364B] leading-relaxed">
              {obs}
            </p>
          </div>
        ))}
      </div>

      {/* Senior Sathi Non-Diagnostic Clinical Safety Notice */}
      <div className="pt-3.5 border-t border-[#DCE4EC] flex items-start gap-2 text-xs text-[#526274]">
        <ShieldCheck className="w-4 h-4 text-[#285F9C] shrink-0 mt-0.5" />
        <p className="text-[11px] text-[#526274] leading-normal">
          <strong>Clinical Advisory:</strong> Aura provides non-diagnostic lifestyle wellness observations for you and Dr. Example. Wearable readings do not constitute definitive medical diagnosis, nor do they replace clinical evaluation.
        </p>
      </div>
    </div>
  );
};

