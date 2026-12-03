import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  ExternalLink,
  HelpCircle,
  RefreshCw,
  XCircle,
} from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../contexts/AppContext";
import { getText } from "../translations/dictionary";
import { EligibilityQuestion, EligibilityResult } from "../types";

export const EligibilityPage: React.FC = () => {
  const { language, user } = useApp();
  const t = getText(language);
  const [searchParams] = useSearchParams();
  const schemeIdParam = searchParams.get("schemeId");

  const [questions, setQuestions] = useState<EligibilityQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<string, unknown>>({ state: "Tamil Nadu" });
  const [stepIndex, setStepIndex] = useState(0);
  const [consentToSave, setConsentToSave] = useState(false);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [outcomeFilter, setOutcomeFilter] = useState<string>("all");
  const [evalResponse, setEvalResponse] = useState<{
    saved: boolean;
    disclaimer_en: string;
    disclaimer_ta: string;
    summary: Record<string, number>;
    results: EligibilityResult[];
  } | null>(null);

  useEffect(() => {
    const url = schemeIdParam
      ? `/eligibility/questions?scheme_ids=${encodeURIComponent(schemeIdParam)}`
      : "/eligibility/questions";
    void api
      .get<{ questions: EligibilityQuestion[] }>(url)
      .then((res) => setQuestions(res.questions))
      .finally(() => setLoading(false));
  }, [schemeIdParam]);

  useEffect(() => {
    if (user?.profile) {
      setAnswers((prev) => ({
        state: user.profile?.state || prev.state || "Tamil Nadu",
        ...(user.profile?.age !== null && user.profile?.age !== undefined ? { age: user.profile.age } : {}),
        ...(user.profile?.gender ? { gender: user.profile.gender } : {}),
        ...(user.profile?.occupation ? { occupation: user.profile.occupation } : {}),
        ...(user.profile?.annual_income !== null && user.profile?.annual_income !== undefined
          ? { annual_income: user.profile.annual_income }
          : {}),
        ...(user.profile?.residence_type ? { residence_type: user.profile.residence_type } : {}),
        ...(user.profile?.is_farmer !== null && user.profile?.is_farmer !== undefined
          ? { is_farmer: user.profile.is_farmer }
          : {}),
        ...(user.profile?.has_disability !== null && user.profile?.has_disability !== undefined
          ? { has_disability: user.profile.has_disability }
          : {}),
        ...(user.profile?.disability_percentage !== null && user.profile?.disability_percentage !== undefined
          ? { disability_percentage: user.profile.disability_percentage }
          : {}),
      }));
    }
  }, [user]);

  const visibleQuestions = questions.filter((q) => {
    if (!q.depends_on) return true;
    return answers[q.depends_on.field] === q.depends_on.value;
  });

  // Group into clean steps of 3 questions each (adaptive to visible questions)
  const chunkSize = 3;
  const steps: EligibilityQuestion[][] = [];
  for (let i = 0; i < visibleQuestions.length; i += chunkSize) {
    steps.push(visibleQuestions.slice(i, i + chunkSize));
  }
  const safeStepIndex = Math.min(stepIndex, Math.max(0, steps.length - 1));
  const currentQuestions = steps[safeStepIndex] || [];

  const handleEvaluate = async () => {
    setSubmitting(true);
    try {
      const payload = {
        scheme_ids: schemeIdParam ? [Number(schemeIdParam)] : null,
        answers,
        consent_to_save: Boolean(user && consentToSave),
      };
      const res = await api.post<NonNullable<typeof evalResponse>>("/eligibility/evaluate", payload);
      setEvalResponse(res);
      setOutcomeFilter("all");
    } finally {
      setSubmitting(false);
    }
  };

  const outcomeBadge = (outcome: EligibilityResult["outcome"]) => {
    switch (outcome) {
      case "appears_eligible":
        return {
          bg: "bg-[#E8F7F3] text-[#15966B]",
          icon: CheckCircle2,
        };
      case "appears_ineligible":
        return {
          bg: "bg-red-50 text-[#CE4D4D]",
          icon: XCircle,
        };
      case "more_info_required":
        return {
          bg: "bg-[#FFF6E8] text-[#D58A26]",
          icon: HelpCircle,
        };
      default:
        return {
          bg: "bg-slate-100 text-[#63758A]",
          icon: AlertTriangle,
        };
    }
  };

  return (
    <div className="space-y-5">
      <div className="bg-white border border-[#DFE8F2] rounded-2xl p-6 space-y-2">
        <h1 className="text-xl font-bold text-[#12345B]">{t.eligibility.title}</h1>
        <p className="text-xs text-[#63758A]">{t.eligibility.subtitle}</p>
        <div className="bg-[#FFF6E8] border border-[#D58A26]/35 rounded-xl px-3.5 py-2.5 text-xs text-[#17324F] flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-[#D58A26] shrink-0 mt-0.5" />
          <span>{t.common.disclaimer}</span>
        </div>
      </div>

      {loading ? (
        <div className="bg-white border border-[#DFE8F2] rounded-2xl p-8 text-center text-sm text-[#63758A]">
          {t.common.loading}
        </div>
      ) : !evalResponse ? (
        <div className="bg-white border border-[#DFE8F2] rounded-2xl p-6 space-y-5 max-w-3xl mx-auto">
          <div className="flex items-center justify-between text-xs text-[#63758A]">
            <span>
              Step {safeStepIndex + 1} of {Math.max(1, steps.length)} ({visibleQuestions.length} adaptive questions)
            </span>
            <div className="flex gap-1.5">
              {steps.map((_, idx) => (
                <button
                  key={idx}
                  type="button"
                  aria-label={`Go to step ${idx + 1}`}
                  onClick={() => setStepIndex(idx)}
                  className={`h-2 w-8 rounded-full transition-colors ${
                    idx <= safeStepIndex ? "bg-[#1768A5]" : "bg-[#DFE8F2]"
                  }`}
                />
              ))}
            </div>
          </div>

          <div className="space-y-4">
            {currentQuestions.map((q) => (
              <div key={q.field} className="space-y-1.5">
                <label className="block text-sm font-semibold text-[#12345B]">
                  {language === "ta" ? q.label_ta : q.label_en}
                </label>
                <p className="text-xs text-[#63758A]">
                  {language === "ta" ? q.help_ta : q.help_en}
                </p>

                {q.type === "select" && q.options && (
                  <select
                    aria-label={q.label_en}
                    value={String(answers[q.field] ?? "")}
                    onChange={(e) =>
                      setAnswers((prev) => ({
                        ...prev,
                        [q.field]: e.target.value || undefined,
                      }))
                    }
                    className="w-full px-3 py-2.5 rounded-xl border border-[#DFE8F2] bg-[#F5F8FC] text-sm"
                  >
                    <option value="">-- Optional / Prefer not to answer yet --</option>
                    {q.options.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {language === "ta" ? opt.label_ta : opt.label_en}
                      </option>
                    ))}
                  </select>
                )}

                {q.type === "number" && (
                  <input
                    type="number"
                    aria-label={q.label_en}
                    min={q.min}
                    max={q.max}
                    value={answers[q.field] !== undefined ? String(answers[q.field]) : ""}
                    onChange={(e) =>
                      setAnswers((prev) => ({
                        ...prev,
                        [q.field]: e.target.value === "" ? undefined : Number(e.target.value),
                      }))
                    }
                    placeholder="Enter value (optional)"
                    className="w-full px-3 py-2.5 rounded-xl border border-[#DFE8F2] bg-[#F5F8FC] text-sm"
                  />
                )}

                {q.type === "boolean" && (
                  <div className="flex gap-2">
                    {[
                      { val: true, label: language === "ta" ? "ஆம்" : "Yes" },
                      { val: false, label: language === "ta" ? "இல்லை" : "No" },
                    ].map((opt) => (
                      <button
                        key={String(opt.val)}
                        type="button"
                        onClick={() => setAnswers((prev) => ({ ...prev, [q.field]: opt.val }))}
                        className={`px-4 py-2 rounded-lg border text-xs font-semibold ${
                          answers[q.field] === opt.val
                            ? "bg-[#12345B] border-[#12345B] text-white"
                            : "border-[#DFE8F2] bg-[#F5F8FC] text-[#17324F]"
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>

          {safeStepIndex === steps.length - 1 && user && (
            <label className="flex items-center gap-2 text-xs text-[#17324F] pt-2 border-t border-[#DFE8F2]">
              <input
                type="checkbox"
                checked={consentToSave}
                onChange={(e) => setConsentToSave(e.target.checked)}
                className="rounded border-[#DFE8F2]"
              />
              <span>{t.eligibility.consentLabel}</span>
            </label>
          )}

          <div className="flex flex-wrap items-center justify-between gap-2 pt-3">
            <button
              type="button"
              disabled={safeStepIndex === 0}
              onClick={() => setStepIndex((i) => Math.max(0, i - 1))}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg border border-[#DFE8F2] text-xs font-semibold disabled:opacity-40"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Previous</span>
            </button>

            <div className="flex items-center gap-2">
              {safeStepIndex < steps.length - 1 && (
                <button
                  type="button"
                  disabled={submitting}
                  onClick={() => void handleEvaluate()}
                  className="px-4 py-2 rounded-lg border border-[#159C8A] text-[#159C8A] hover:bg-[#E8F7F3] text-xs font-semibold"
                >
                  Evaluate Now
                </button>
              )}

              {safeStepIndex < steps.length - 1 ? (
                <button
                  type="button"
                  onClick={() => setStepIndex((i) => Math.min(steps.length - 1, i + 1))}
                  className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-lg bg-[#12345B] hover:bg-[#1768A5] text-white text-xs font-semibold"
                >
                  <span>Next</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              ) : (
                <button
                  type="button"
                  disabled={submitting}
                  onClick={() => void handleEvaluate()}
                  className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-lg bg-[#159C8A] hover:bg-[#15966B] text-white text-xs font-semibold"
                >
                  <span>{submitting ? t.common.loading : t.eligibility.evaluateBtn}</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              )}
            </div>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          {/* Summary & Filter Bar */}
          <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-2 text-xs">
              <button
                type="button"
                onClick={() => setOutcomeFilter("all")}
                className={`px-3 py-1.5 rounded-lg font-semibold border ${
                  outcomeFilter === "all"
                    ? "bg-[#12345B] text-white border-[#12345B]"
                    : "bg-[#F5F8FC] text-[#17324F] border-[#DFE8F2]"
                }`}
              >
                All ({evalResponse.results.length})
              </button>
              <button
                type="button"
                onClick={() => setOutcomeFilter("appears_eligible")}
                className={`px-3 py-1.5 rounded-lg font-semibold border ${
                  outcomeFilter === "appears_eligible"
                    ? "bg-[#15966B] text-white border-[#15966B]"
                    : "bg-[#E8F7F3] text-[#15966B] border-[#E8F7F3]"
                }`}
              >
                Appears Eligible ({evalResponse.summary.appears_eligible})
              </button>
              <button
                type="button"
                onClick={() => setOutcomeFilter("more_info_required")}
                className={`px-3 py-1.5 rounded-lg font-semibold border ${
                  outcomeFilter === "more_info_required"
                    ? "bg-[#D58A26] text-white border-[#D58A26]"
                    : "bg-[#FFF6E8] text-[#D58A26] border-[#FFF6E8]"
                }`}
              >
                More Info Needed ({evalResponse.summary.more_info_required})
              </button>
              <button
                type="button"
                onClick={() => setOutcomeFilter("appears_ineligible")}
                className={`px-3 py-1.5 rounded-lg font-semibold border ${
                  outcomeFilter === "appears_ineligible"
                    ? "bg-[#CE4D4D] text-white border-[#CE4D4D]"
                    : "bg-red-50 text-[#CE4D4D] border-red-100"
                }`}
              >
                Appears Ineligible ({evalResponse.summary.appears_ineligible})
              </button>
            </div>
            <button
              type="button"
              onClick={() => setEvalResponse(null)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#12345B] text-white text-xs font-semibold"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>{t.eligibility.rerunBtn}</span>
            </button>
          </div>

          {/* Per-Scheme Result Breakdown */}
          <div className="space-y-3">
            {evalResponse.results
              .filter((r) => outcomeFilter === "all" || r.outcome === outcomeFilter)
              .map((r) => {
              const badge = outcomeBadge(r.outcome);
              const Icon = badge.icon;
              return (
                <div
                  key={r.scheme_id}
                  className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div>
                      <Link
                        to={`/schemes/${r.scheme_slug}`}
                        className="text-base font-bold text-[#12345B] hover:text-[#1768A5]"
                      >
                        {language === "ta" && r.scheme_title_ta ? r.scheme_title_ta : r.scheme_title}
                      </Link>
                      <div className="text-xs text-[#63758A]">{r.department_name}</div>
                    </div>
                    <span
                      className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold ${badge.bg}`}
                    >
                      <Icon className="w-3.5 h-3.5" />
                      <span>{language === "ta" ? r.outcome_label_ta : r.outcome_label_en}</span>
                    </span>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                    <div className="bg-[#F5F8FC] rounded-xl p-3">
                      <div className="font-semibold text-[#15966B] mb-1">
                        {t.eligibility.satisfied}
                      </div>
                      {r.satisfied_conditions.length === 0 ? (
                        <p className="text-[#63758A]">None confirmed yet.</p>
                      ) : (
                        <ul className="list-disc pl-4 space-y-0.5 text-[#17324F]">
                          {r.satisfied_conditions.map((c, idx) => (
                            <li key={idx}>
                              {language === "ta" ? c.description_ta : c.description_en}
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>

                    <div className="bg-[#F5F8FC] rounded-xl p-3">
                      <div className="font-semibold text-[#CE4D4D] mb-1">
                        {t.eligibility.unsatisfied}
                      </div>
                      {r.unsatisfied_conditions.length === 0 ? (
                        <p className="text-[#63758A]">No disqualifying mismatches found.</p>
                      ) : (
                        <ul className="list-disc pl-4 space-y-0.5 text-[#17324F]">
                          {r.unsatisfied_conditions.map((c, idx) => (
                            <li key={idx}>
                              {language === "ta" ? c.description_ta : c.description_en}
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>

                    <div className="bg-[#F5F8FC] rounded-xl p-3">
                      <div className="font-semibold text-[#D58A26] mb-1">
                        {t.eligibility.missing}
                      </div>
                      {r.missing_information.length === 0 ? (
                        <p className="text-[#63758A]">All structured rule fields provided.</p>
                      ) : (
                        <ul className="list-disc pl-4 space-y-0.5 text-[#17324F]">
                          {r.missing_information.map((c, idx) => (
                            <li key={idx}>
                              {language === "ta" ? c.description_ta : c.description_en}
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                  </div>

                  <div className="text-[11px] text-[#63758A] flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[#DFE8F2]">
                    <div>
                      <span className="font-semibold text-[#12345B]">
                        {t.eligibility.verifyBefore}:{" "}
                      </span>
                      {r.verify_before_applying[0]}
                    </div>
                    <a
                      href={r.official_information_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-[#1768A5] hover:underline font-medium shrink-0"
                    >
                      <span>{t.common.officialSource}</span>
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
