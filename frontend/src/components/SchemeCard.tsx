import React from "react";
import { Link } from "react-router-dom";
import { Bookmark, CheckCircle2, ExternalLink, Scale } from "lucide-react";
import { useApp } from "../contexts/AppContext";
import { getText } from "../translations/dictionary";
import { SchemeSummary } from "../types";

interface Props {
  scheme: SchemeSummary;
  onAuthRequired?: () => void;
  recommendationNote?: string;
}

export const SchemeCard: React.FC<Props> = ({ scheme, onAuthRequired, recommendationNote }) => {
  const { language, user, savedSchemeIds, toggleSaveScheme, compareIds, toggleCompareId } = useApp();
  const t = getText(language);

  const ta = scheme.tamil_translation;
  const title = language === "ta" && ta?.short_title ? ta.short_title : scheme.short_title;
  const desc = language === "ta" && ta?.description ? ta.description : scheme.description;
  const dept =
    language === "ta" && scheme.department_name_ta
      ? scheme.department_name_ta
      : scheme.department_name_en;
  const cat =
    language === "ta" && scheme.category_name_ta ? scheme.category_name_ta : scheme.category_name_en;
  const elig =
    language === "ta" && ta?.eligibility_summary
      ? ta.eligibility_summary
      : scheme.eligibility_summary;

  const isSaved = savedSchemeIds.has(scheme.id);
  const inCompare = compareIds.includes(scheme.id);

  const handleSave = async () => {
    if (!user) {
      if (onAuthRequired) onAuthRequired();
      return;
    }
    await toggleSaveScheme(scheme.id);
  };

  return (
    <article className="bg-white border border-[#DFE8F2] rounded-xl p-4 flex flex-col justify-between gap-3">
      <div className="space-y-2.5">
        <div className="flex items-start justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="px-2 py-0.5 rounded-md bg-[#DCEEFF] text-[#12345B] text-[11px] font-medium">
              {cat}
            </span>
            <span className="px-2 py-0.5 rounded-md bg-[#F5F8FC] border border-[#DFE8F2] text-[#63758A] text-[11px] font-medium">
              {scheme.government_level === "central" ? "Central Govt." : "Tamil Nadu Govt."}
            </span>
          </div>
          {scheme.verification_status === "verified" && (
            <span
              className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-[#E8F7F3] text-[#15966B] text-[11px] font-semibold shrink-0"
              title={
                scheme.last_verified_date
                  ? `${t.common.lastVerified}: ${scheme.last_verified_date}`
                  : t.common.verifiedBadge
              }
            >
              <CheckCircle2 className="w-3 h-3" />
              {t.common.verifiedBadge}
            </span>
          )}
        </div>

        <div>
          <Link
            to={`/schemes/${scheme.slug}`}
            className="text-base font-semibold text-[#12345B] hover:text-[#1768A5] leading-snug block"
          >
            {title}
          </Link>
          <p className="text-xs text-[#63758A] mt-0.5">{dept}</p>
        </div>

        <p className="text-xs text-[#17324F] line-clamp-2 leading-relaxed">{desc}</p>

        {scheme.benefit_amount_text && (
          <div className="text-xs font-medium text-[#159C8A] bg-[#E8F7F3]/70 px-2.5 py-1.5 rounded-lg">
            {scheme.benefit_amount_text}
          </div>
        )}

        <p className="text-[11px] text-[#63758A] line-clamp-2">
          <span className="font-semibold text-[#17324F]">Eligibility: </span>
          {elig}
        </p>

        {recommendationNote && (
          <div className="text-[11px] bg-[#F5F8FC] border border-[#DFE8F2] rounded-lg px-2.5 py-1.5 text-[#17324F]">
            {recommendationNote}
          </div>
        )}

        {scheme.match_reasons.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {scheme.match_reasons.slice(0, 2).map((reason) => (
              <span
                key={reason}
                className="text-[10px] px-2 py-0.5 rounded bg-[#F5F8FC] border border-[#DFE8F2] text-[#63758A]"
              >
                {reason}
              </span>
            ))}
          </div>
        )}
      </div>

      <div className="pt-2.5 border-t border-[#DFE8F2] flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Link
            to={`/schemes/${scheme.slug}`}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#12345B] text-white text-xs font-semibold hover:bg-[#1768A5] transition-colors"
          >
            <span>{t.home.viewDetails}</span>
          </Link>
          <button
            type="button"
            onClick={() => void handleSave()}
            className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border text-xs font-medium transition-colors ${
              isSaved
                ? "bg-[#E8F7F3] border-[#159C8A] text-[#15966B]"
                : "border-[#DFE8F2] text-[#17324F] hover:bg-[#F5F8FC]"
            }`}
          >
            <Bookmark className="w-3.5 h-3.5" />
            <span>{isSaved ? t.home.savedScheme : t.home.saveScheme}</span>
          </button>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => toggleCompareId(scheme.id)}
            className={`inline-flex items-center gap-1 px-2 py-1 rounded-md border text-[11px] font-medium ${
              inCompare
                ? "bg-[#DCEEFF] border-[#1768A5] text-[#12345B]"
                : "border-[#DFE8F2] text-[#63758A] hover:text-[#12345B]"
            }`}
          >
            <Scale className="w-3 h-3" />
            <span>{inCompare ? "Added" : t.common.compareAdded}</span>
          </button>
          <a
            href={scheme.official_information_url}
            target="_blank"
            rel="noreferrer"
            aria-label={`Official source for ${title}`}
            className="text-[#1768A5] hover:text-[#12345B] p-1"
          >
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        </div>
      </div>
    </article>
  );
};
