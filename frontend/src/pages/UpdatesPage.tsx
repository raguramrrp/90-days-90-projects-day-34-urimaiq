import React, { useEffect, useState } from "react";
import { ExternalLink, Megaphone, MessageSquare, Send } from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../contexts/AppContext";
import { getText } from "../translations/dictionary";
import { SchemeUpdateItem } from "../types";

interface AssistantResponse {
  found: boolean;
  official_summary: string;
  general_guidance: string;
  citations: {
    scheme_id: number;
    scheme_title: string;
    source_url: string;
    last_verified_date: string | null;
  }[];
  disclaimer: string;
}

export const UpdatesPage: React.FC = () => {
  const { language } = useApp();
  const t = getText(language);

  const [updates, setUpdates] = useState<SchemeUpdateItem[]>([]);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<AssistantResponse | null>(null);
  const [asking, setAsking] = useState(false);

  useEffect(() => {
    void api.get<SchemeUpdateItem[]>("/schemes/updates?limit=30").then(setUpdates);
  }, []);

  const handleAsk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;
    setAsking(true);
    try {
      const res = await api.post<AssistantResponse>("/schemes/assistant", {
        question: question.trim(),
        language,
      });
      setAnswer(res);
    } finally {
      setAsking(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
      {/* Left: Verified Scheme Updates */}
      <section className="lg:col-span-7 bg-white border border-[#DFE8F2] rounded-2xl p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Megaphone className="w-5 h-5 text-[#1768A5]" />
          <h1 className="text-xl font-bold text-[#12345B]">{t.updates.updatesSection}</h1>
        </div>
        <div className="divide-y divide-[#DFE8F2]">
          {updates.map((u) => (
            <article key={u.id} className="py-4 space-y-1.5">
              <div className="flex items-start justify-between gap-3">
                <h2 className="text-sm font-bold text-[#12345B]">
                  {language === "ta" && u.title_ta ? u.title_ta : u.title_en}
                </h2>
                <span className="text-[11px] text-[#15966B] bg-[#E8F7F3] px-2 py-0.5 rounded-full shrink-0">
                  Verified: {u.verified_date || u.published_date}
                </span>
              </div>
              <p className="text-xs text-[#63758A]">{u.department_name}</p>
              <p className="text-xs text-[#17324F]">
                {language === "ta" && u.summary_ta ? u.summary_ta : u.summary_en}
              </p>
              <a
                href={u.source_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-xs text-[#1768A5] hover:underline"
              >
                <span>{t.common.officialSource}</span>
                <ExternalLink className="w-3 h-3" />
              </a>
            </article>
          ))}
        </div>
      </section>

      {/* Right: Grounded Citizen Assistance Assistant */}
      <section className="lg:col-span-5 bg-white border border-[#DFE8F2] rounded-2xl p-6 space-y-4 h-fit">
        <div className="flex items-center gap-2">
          <MessageSquare className="w-5 h-5 text-[#159C8A]" />
          <h2 className="text-base font-bold text-[#12345B]">{t.updates.assistantSection}</h2>
        </div>
        <p className="text-xs text-[#63758A]">
          Retrieves answers strictly from verified scheme records in Tamil or English, citing
          official portals and verification dates.
        </p>

        <form onSubmit={handleAsk} className="space-y-2.5">
          <textarea
            rows={3}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder={t.updates.assistantPlaceholder}
            className="w-full px-3 py-2 rounded-xl border border-[#DFE8F2] bg-[#F5F8FC] text-xs"
          />
          <div className="flex flex-wrap gap-1.5">
            {[
              "Which schemes are available for students?",
              "What documents are required for TN Women Household Assistance?",
              "விவசாயிகளுக்கான திட்டங்கள் என்ன?",
            ].map((sample) => (
              <button
                key={sample}
                type="button"
                onClick={() => setQuestion(sample)}
                className="text-[11px] px-2.5 py-1 rounded-full bg-[#F5F8FC] border border-[#DFE8F2] text-[#17324F] hover:bg-[#DCEEFF]"
              >
                {sample}
              </button>
            ))}
          </div>
          <button
            type="submit"
            disabled={asking}
            className="w-full inline-flex items-center justify-center gap-1.5 py-2.5 rounded-xl bg-[#12345B] hover:bg-[#1768A5] text-white text-xs font-semibold"
          >
            <Send className="w-3.5 h-3.5" />
            <span>{asking ? t.common.loading : t.updates.askBtn}</span>
          </button>
        </form>

        {answer && (
          <div className="bg-[#F5F8FC] border border-[#DFE8F2] rounded-xl p-4 space-y-3 text-xs">
            <div>
              <div className="font-bold text-[#12345B] mb-1">
                {t.updates.officialSectionLabel}
              </div>
              <p className="text-[#17324F] whitespace-pre-line leading-relaxed">
                {answer.official_summary}
              </p>
            </div>
            <div className="pt-2 border-t border-[#DFE8F2]">
              <div className="font-semibold text-[#1768A5] mb-0.5">
                {t.updates.guidanceSectionLabel}
              </div>
              <p className="text-[#63758A]">{answer.general_guidance}</p>
            </div>
            {answer.citations.length > 0 && (
              <div className="pt-2 border-t border-[#DFE8F2] space-y-1">
                <div className="font-semibold text-[#12345B]">Official Citations:</div>
                {answer.citations.map((c) => (
                  <div key={c.scheme_id} className="flex items-center justify-between gap-2">
                    <a
                      href={c.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-[#1768A5] hover:underline truncate"
                    >
                      {c.scheme_title} ({c.source_url})
                    </a>
                    <span className="text-[10px] text-[#63758A] shrink-0">
                      {c.last_verified_date || "Verified"}
                    </span>
                  </div>
                ))}
              </div>
            )}
            <div className="text-[11px] text-[#D58A26]">{answer.disclaimer}</div>
          </div>
        )}
      </section>
    </div>
  );
};
