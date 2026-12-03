import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertTriangle,
  Bookmark,
  Calculator,
  CheckCircle2,
  ClipboardCheck,
  ExternalLink,
  FileText,
  FolderPlus,
  MessageSquare,
  Scale,
  Share2,
} from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../contexts/AppContext";
import { getText } from "../translations/dictionary";
import { SchemeDetail } from "../types";
import { SchemeCard } from "../components/SchemeCard";

interface ChecklistItem {
  scheme_document_id: number;
  document_name_en: string;
  document_name_ta: string;
  why_needed_en: string;
  why_needed_ta: string;
  is_required: boolean;
  accepted_formats: string | null;
  instructions_en: string;
  status: string;
}

export const SchemeDetailPage: React.FC = () => {
  const { slug } = useParams<{ slug: string }>();
  const { language, user, savedSchemeIds, toggleSaveScheme, compareIds, toggleCompareId } = useApp();
  const t = getText(language);
  const navigate = useNavigate();

  const [scheme, setScheme] = useState<SchemeDetail | null>(null);
  const [checklist, setChecklist] = useState<ChecklistItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  // Benefit calculator state
  const [calcInput, setCalcInput] = useState<string>("12");
  const [calcResult, setCalcResult] = useState<{
    available: boolean;
    estimated_amount: number | null;
    maximum_limit: number | null;
    formula_explanation: string;
    assumptions: string[];
    disclaimer: string;
  } | null>(null);

  // Assistant state
  const [question, setQuestion] = useState("");
  const [assistantAnswer, setAssistantAnswer] = useState<{
    official_summary: string;
    general_guidance: string;
    disclaimer: string;
  } | null>(null);

  const loadScheme = useCallback(async () => {
    if (!slug) return;
    setLoading(true);
    setError(null);
    try {
      const detail = await api.get<SchemeDetail>(`/schemes/${slug}`);
      setScheme(detail);
      if (detail.benefit_calc_config?.type === "percentage") {
        setCalcInput("1000000");
      } else if (detail.benefit_calc_config?.type === "unit") {
        setCalcInput("3");
      } else {
        setCalcInput("12");
      }
      const cl = await api.get<ChecklistItem[]>(`/citizen/checklists/${detail.id}`);
      setChecklist(cl);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load scheme.");
    } finally {
      setLoading(false);
    }
  }, [slug]);

  useEffect(() => {
    void loadScheme();
  }, [loadScheme]);

  if (loading) {
    return (
      <div className="bg-white border border-[#DFE8F2] rounded-2xl p-10 text-center text-sm text-[#63758A]">
        {t.common.loading}
      </div>
    );
  }
  if (error || !scheme) {
    return (
      <div className="bg-white border border-[#DFE8F2] rounded-2xl p-10 text-center space-y-3">
        <p className="text-sm text-[#CE4D4D]">{error || "Scheme not found."}</p>
        <Link to="/discover" className="text-xs text-[#1768A5] underline">
          Back to Discover
        </Link>
      </div>
    );
  }

  const ta = scheme.tamil_translation;
  const title = language === "ta" && ta?.short_title ? ta.short_title : scheme.short_title;
  const desc = language === "ta" && ta?.description ? ta.description : scheme.description;
  const elig =
    language === "ta" && ta?.eligibility_summary
      ? ta.eligibility_summary
      : scheme.eligibility_summary;
  const ben =
    language === "ta" && ta?.benefits_summary ? ta.benefits_summary : scheme.benefits_summary;
  const proc =
    language === "ta" && ta?.application_process ? ta.application_process : scheme.application_process;
  const dept =
    language === "ta" && scheme.department_name_ta
      ? scheme.department_name_ta
      : scheme.department_name_en;

  const isSaved = savedSchemeIds.has(scheme.id);
  const inCompare = compareIds.includes(scheme.id);

  const handleTrackApplication = async () => {
    if (!user) {
      navigate("/auth");
      return;
    }
    await api.post("/citizen/applications", {
      scheme_id: scheme.id,
      status: "preparing_documents",
      notes: "Added from scheme detail page",
      next_action: "Review required documents checklist",
    });
    setActionMsg("Added to your personal Application Tracker.");
  };

  const handleChecklistChange = async (docId: number, statusVal: string) => {
    if (!user) {
      navigate("/auth");
      return;
    }
    await api.put("/citizen/checklists", {
      scheme_id: scheme.id,
      scheme_document_id: docId,
      status: statusVal,
      notes: "",
    });
    setChecklist((prev) =>
      prev.map((d) => (d.scheme_document_id === docId ? { ...d, status: statusVal } : d))
    );
  };

  const handleCalculate = async (e: React.FormEvent) => {
    e.preventDefault();
    const cfgType = scheme.benefit_calc_config?.type;
    const payloadInputs =
      cfgType === "percentage"
        ? { amount: Number(calcInput || 0) }
        : { units: Number(calcInput || 1) };
    const res = await api.post<NonNullable<typeof calcResult>>("/schemes/calculate-benefit", {
      scheme_id: scheme.id,
      inputs: payloadInputs,
    });
    setCalcResult(res);
  };

  const handleAsk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;
    const res = await api.post<NonNullable<typeof assistantAnswer>>("/schemes/assistant", {
      question,
      language,
      scheme_id: scheme.id,
    });
    setAssistantAnswer(res);
  };

  const handleShare = async () => {
    const url = window.location.href;
    if (navigator.clipboard) {
      await navigator.clipboard.writeText(url);
      setActionMsg("Scheme link copied to clipboard.");
    }
  };

  return (
    <div className="space-y-5">
      {/* Disclaimer Banner */}
      <div className="bg-[#FFF6E8] border border-[#D58A26]/40 rounded-xl px-4 py-3 flex items-start gap-2.5 text-xs text-[#17324F]">
        <AlertTriangle className="w-4 h-4 text-[#D58A26] shrink-0 mt-0.5" />
        <span>{scheme.disclaimer}</span>
      </div>

      {/* Header Card */}
      <section className="bg-white border border-[#DFE8F2] rounded-2xl p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="px-2.5 py-1 rounded-md bg-[#DCEEFF] text-[#12345B] text-xs font-semibold">
              {language === "ta" && scheme.category_name_ta
                ? scheme.category_name_ta
                : scheme.category_name_en}
            </span>
            <span className="px-2.5 py-1 rounded-md bg-[#F5F8FC] border border-[#DFE8F2] text-xs text-[#63758A]">
              {scheme.government_level === "central" ? "Central Government" : "Tamil Nadu Government"}
            </span>
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-[#E8F7F3] text-[#15966B] text-xs font-semibold">
              <CheckCircle2 className="w-3.5 h-3.5" />
              {t.common.verifiedBadge} ({scheme.last_verified_date || "Verified"})
            </span>
          </div>
          <span className="text-xs text-[#63758A]">
            Code: {scheme.scheme_code} · v{scheme.current_version}
          </span>
        </div>

        <div>
          <h1 className="text-2xl font-bold text-[#12345B]">{title}</h1>
          <p className="text-xs text-[#63758A] mt-1">
            Official Name: <span className="font-medium text-[#17324F]">{scheme.official_name}</span> ·{" "}
            {dept}
          </p>
        </div>

        {/* Actions */}
        <div className="flex flex-wrap items-center gap-2.5 pt-2">
          <Link
            to={`/eligibility?schemeId=${scheme.id}`}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#12345B] hover:bg-[#1768A5] text-white text-xs font-semibold"
          >
            <ClipboardCheck className="w-4 h-4" />
            <span>Check my eligibility</span>
          </Link>
          <button
            type="button"
            onClick={() => (user ? void toggleSaveScheme(scheme.id) : navigate("/auth"))}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-[#DFE8F2] hover:bg-[#F5F8FC] text-xs font-semibold text-[#12345B]"
          >
            <Bookmark className="w-4 h-4 text-[#159C8A]" />
            <span>{isSaved ? t.home.savedScheme : t.home.saveScheme}</span>
          </button>
          <button
            type="button"
            onClick={() => toggleCompareId(scheme.id)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-[#DFE8F2] hover:bg-[#F5F8FC] text-xs font-semibold text-[#12345B]"
          >
            <Scale className="w-4 h-4 text-[#1768A5]" />
            <span>{inCompare ? "Added to Compare" : "Compare scheme"}</span>
          </button>
          <button
            type="button"
            onClick={() => void handleTrackApplication()}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-[#DFE8F2] hover:bg-[#F5F8FC] text-xs font-semibold text-[#12345B]"
          >
            <FolderPlus className="w-4 h-4 text-[#1768A5]" />
            <span>Add to application tracker</span>
          </button>
          <a
            href={scheme.official_application_url || scheme.official_information_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-[#E8F7F3] text-[#15966B] text-xs font-semibold hover:opacity-90"
          >
            <span>Official Application Portal</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
          <button
            type="button"
            onClick={() => void handleShare()}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-[#DFE8F2] text-xs text-[#63758A] hover:text-[#12345B]"
          >
            <Share2 className="w-3.5 h-3.5" />
            <span>Share</span>
          </button>
          <Link
            to={`/support?reportSchemeId=${scheme.id}`}
            className="text-xs text-[#63758A] hover:text-[#CE4D4D] underline ml-auto"
          >
            Report incorrect info
          </Link>
        </div>

        {actionMsg && (
          <div className="text-xs text-[#15966B] bg-[#E8F7F3] px-3 py-2 rounded-lg">{actionMsg}</div>
        )}
      </section>

      {/* Main 12 Sections Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 space-y-5">
          {/* 1. Overview */}
          <section className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-2">
            <h2 className="text-base font-bold text-[#12345B]">1. Overview</h2>
            <p className="text-sm text-[#17324F] leading-relaxed">{desc}</p>
          </section>

          {/* 2. Benefits + Optional Verified Benefit Calculator */}
          <section className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3">
            <h2 className="text-base font-bold text-[#12345B]">2. Benefits</h2>
            <p className="text-sm text-[#17324F] leading-relaxed">{ben}</p>
            {scheme.benefit_amount_text && (
              <div className="inline-block px-3 py-1.5 rounded-lg bg-[#E8F7F3] text-[#15966B] text-xs font-semibold">
                Stated Benefit: {scheme.benefit_amount_text}
              </div>
            )}

            {scheme.has_calculator && scheme.benefit_calc_config && (
              <div className="mt-3 pt-3 border-t border-[#DFE8F2] space-y-3">
                <div className="flex items-center gap-2 text-sm font-semibold text-[#12345B]">
                  <Calculator className="w-4 h-4 text-[#1768A5]" />
                  <span>Benefit Estimator (Based on Verified Scheme Formula)</span>
                </div>
                <form onSubmit={handleCalculate} className="flex flex-wrap items-end gap-3">
                  <div>
                    <label className="block text-xs text-[#63758A] mb-1">
                      {String(scheme.benefit_calc_config.unit_label || "Units")}
                    </label>
                    <input
                      type="number"
                      min={1}
                      value={calcInput}
                      onChange={(e) => setCalcInput(e.target.value)}
                      className="px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC] text-sm w-48"
                    />
                  </div>
                  <button
                    type="submit"
                    className="px-4 py-2 rounded-lg bg-[#1768A5] text-white text-xs font-semibold"
                  >
                    Calculate Estimate
                  </button>
                </form>

                {calcResult && calcResult.available && (
                  <div className="bg-[#F5F8FC] border border-[#DFE8F2] rounded-xl p-3.5 text-xs space-y-1.5">
                    <div className="text-sm font-bold text-[#12345B]">
                      Estimated Benefit: ₹{calcResult.estimated_amount?.toLocaleString("en-IN")}
                      {calcResult.maximum_limit
                        ? ` (Max limit: ₹${calcResult.maximum_limit.toLocaleString("en-IN")})`
                        : ""}
                    </div>
                    <p className="text-[#17324F]">{calcResult.formula_explanation}</p>
                    <ul className="list-disc pl-4 text-[#63758A]">
                      {calcResult.assumptions.map((a) => (
                        <li key={a}>{a}</li>
                      ))}
                    </ul>
                    <p className="text-[#D58A26] font-medium">{calcResult.disclaimer}</p>
                  </div>
                )}
              </div>
            )}
          </section>

          {/* 3. Who can apply & 4. Eligibility requirements */}
          <section className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3">
            <h2 className="text-base font-bold text-[#12345B]">3. Who Can Apply</h2>
            <div className="flex flex-wrap gap-2">
              {scheme.beneficiary_groups.map((bg) => (
                <span
                  key={bg}
                  className="px-2.5 py-1 rounded-full bg-[#DCEEFF] text-[#12345B] text-xs font-medium"
                >
                  {bg}
                </span>
              ))}
            </div>

            <h2 className="text-base font-bold text-[#12345B] pt-2">
              4. Eligibility Requirements
            </h2>
            <p className="text-sm text-[#17324F]">{elig}</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs pt-1">
              <div className="p-3 rounded-xl bg-[#F5F8FC] border border-[#DFE8F2]">
                <div className="font-semibold text-[#12345B]">Age Criteria</div>
                <div className="text-[#63758A] mt-0.5">{scheme.age_requirements || "Verify on portal"}</div>
              </div>
              <div className="p-3 rounded-xl bg-[#F5F8FC] border border-[#DFE8F2]">
                <div className="font-semibold text-[#12345B]">Income Criteria</div>
                <div className="text-[#63758A] mt-0.5">{scheme.income_requirements || "Verify on portal"}</div>
              </div>
              <div className="p-3 rounded-xl bg-[#F5F8FC] border border-[#DFE8F2]">
                <div className="font-semibold text-[#12345B]">Occupation</div>
                <div className="text-[#63758A] mt-0.5">{scheme.occupation_requirements || "Verify on portal"}</div>
              </div>
              <div className="p-3 rounded-xl bg-[#F5F8FC] border border-[#DFE8F2]">
                <div className="font-semibold text-[#12345B]">Education</div>
                <div className="text-[#63758A] mt-0.5">{scheme.education_requirements || "No requirement stated"}</div>
              </div>
            </div>
            {scheme.other_conditions && (
              <p className="text-xs text-[#63758A]">{scheme.other_conditions}</p>
            )}
          </section>

          {/* 5. Required Documents (Interactive Checklist) */}
          <section className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold text-[#12345B]">5. Required Documents Checklist</h2>
              {!user && (
                <span className="text-[11px] text-[#63758A]">Sign in to save checklist status</span>
              )}
            </div>
            <div className="space-y-2.5">
              {checklist.map((doc) => (
                <div
                  key={doc.scheme_document_id}
                  className="border border-[#DFE8F2] rounded-xl p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <FileText className="w-4 h-4 text-[#1768A5] shrink-0" />
                      <span className="text-sm font-semibold text-[#12345B]">
                        {language === "ta" && doc.document_name_ta
                          ? doc.document_name_ta
                          : doc.document_name_en}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                          doc.is_required
                            ? "bg-[#DCEEFF] text-[#12345B]"
                            : "bg-[#F5F8FC] text-[#63758A]"
                        }`}
                      >
                        {doc.is_required ? "Required" : "Optional"}
                      </span>
                    </div>
                    <p className="text-xs text-[#63758A]">
                      {language === "ta" && doc.why_needed_ta ? doc.why_needed_ta : doc.why_needed_en}
                    </p>
                    {doc.accepted_formats && (
                      <p className="text-[11px] text-[#63758A]">
                        Formats: {doc.accepted_formats} · {doc.instructions_en}
                      </p>
                    )}
                  </div>
                  <select
                    aria-label={`Checklist status for ${doc.document_name_en}`}
                    value={doc.status}
                    onChange={(e) =>
                      void handleChecklistChange(doc.scheme_document_id, e.target.value)
                    }
                    className="px-2.5 py-1.5 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC] text-xs font-medium shrink-0"
                  >
                    <option value="need_to_obtain">Need to obtain</option>
                    <option value="available">Available</option>
                    <option value="not_available">Not available</option>
                    <option value="not_applicable">Not applicable</option>
                  </select>
                </div>
              ))}
            </div>
          </section>

          {/* 6. Application Process & 11. FAQs */}
          <section className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3">
            <h2 className="text-base font-bold text-[#12345B]">6. Application Process</h2>
            <p className="text-sm text-[#17324F] leading-relaxed">{proc}</p>

            {scheme.faqs.length > 0 && (
              <div className="pt-4 border-t border-[#DFE8F2] space-y-2.5">
                <h2 className="text-base font-bold text-[#12345B]">
                  11. Frequently Asked Questions
                </h2>
                {scheme.faqs.map((f) => (
                  <div key={f.id} className="bg-[#F5F8FC] rounded-xl p-3.5 text-xs space-y-1">
                    <div className="font-semibold text-[#12345B]">
                      {language === "ta" && f.question_ta ? f.question_ta : f.question_en}
                    </div>
                    <div className="text-[#17324F]">
                      {language === "ta" && f.answer_ta ? f.answer_ta : f.answer_en}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>

        {/* Right Column: Official Metadata (7-10) & Scheme Q&A Assistant */}
        <div className="lg:col-span-4 space-y-5">
          <section className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3 text-xs">
            <h2 className="text-base font-bold text-[#12345B]">Official Source & Verification</h2>
            <div>
              <div className="text-[#63758A]">7. Application Deadline</div>
              <div className="font-semibold text-[#12345B] mt-0.5">
                {scheme.application_end_date || "Ongoing / Verify current schedule on official portal"}
              </div>
            </div>
            <div>
              <div className="text-[#63758A]">8. Official Application Link</div>
              <a
                href={scheme.official_application_url || scheme.official_information_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-[#1768A5] hover:underline font-medium mt-0.5 break-all"
              >
                <span>{scheme.official_application_url || scheme.official_information_url}</span>
                <ExternalLink className="w-3 h-3 shrink-0" />
              </a>
            </div>
            <div>
              <div className="text-[#63758A]">9. Official Information Source</div>
              <a
                href={scheme.official_information_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-[#1768A5] hover:underline font-medium mt-0.5 break-all"
              >
                <span>{scheme.official_information_url}</span>
                <ExternalLink className="w-3 h-3 shrink-0" />
              </a>
              {scheme.sources.map((src) => (
                <div key={src.id} className="text-[11px] text-[#63758A] mt-1">
                  Source Org: {src.source_organisation}
                </div>
              ))}
            </div>
            <div>
              <div className="text-[#63758A]">10. Last Verification Date</div>
              <div className="font-semibold text-[#15966B] mt-0.5">
                {scheme.last_verified_date || "Pending"}
              </div>
            </div>
          </section>

          {/* Grounded Scheme Question Assistant */}
          <section className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3">
            <div className="flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-[#1768A5]" />
              <h2 className="text-sm font-bold text-[#12345B]">Ask About This Scheme</h2>
            </div>
            <form onSubmit={handleAsk} className="space-y-2">
              <input
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask about documents, rules, or how to apply..."
                className="w-full px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC] text-xs"
              />
              <button
                type="submit"
                className="w-full py-2 rounded-lg bg-[#12345B] hover:bg-[#1768A5] text-white text-xs font-semibold"
              >
                Get Verified Answer
              </button>
            </form>
            {assistantAnswer && (
              <div className="bg-[#F5F8FC] border border-[#DFE8F2] rounded-xl p-3 text-xs space-y-2">
                <div className="font-semibold text-[#12345B]">From Verified Records:</div>
                <p className="text-[#17324F] whitespace-pre-line">{assistantAnswer.official_summary}</p>
                <div className="text-[#63758A]">{assistantAnswer.general_guidance}</div>
                <div className="text-[11px] text-[#D58A26]">{assistantAnswer.disclaimer}</div>
              </div>
            )}
          </section>
        </div>
      </div>

      {/* 12. Related Schemes */}
      {scheme.related_schemes.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-base font-bold text-[#12345B]">12. Related Verified Schemes</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {scheme.related_schemes.map((rs) => (
              <SchemeCard key={rs.id} scheme={rs} onAuthRequired={() => navigate("/auth")} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
};
