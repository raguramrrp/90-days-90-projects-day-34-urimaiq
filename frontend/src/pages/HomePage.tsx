import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Accessibility,
  ArrowRight,
  Bookmark,
  Briefcase,
  Building2,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  FileSearch,
  GraduationCap,
  Grid,
  Headset,
  HeartPulse,
  Home as HomeIcon,
  Megaphone,
  Search,
  ShieldCheck,
  Sprout,
  UserCheck,
  Users,
  Wallet,
} from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../contexts/AppContext";
import { getText } from "../translations/dictionary";
import { Category, SchemeSummary, SchemeUpdateItem } from "../types";
import {
  ClipboardIllustration,
  ScaleIllustration,
  SecretariatIllustration,
} from "../components/SchemeIllustrations";

interface HomeStats {
  verified_schemes_count: number;
  departments_count: number;
  categories_count: number;
  authenticated: boolean;
  matching_profile_count: number | null;
  saved_schemes_count: number | null;
  tracked_applications_count: number | null;
  latest_assessment_eligible_count: number | null;
}

interface RecommendationItem {
  scheme: SchemeSummary;
  relevance_score: number;
  explanation_en: string;
  explanation_ta: string;
  matched_factors: string[];
}

const CATEGORY_STYLES: Record<string, { icon: React.ElementType; bg: string; iconColor: string }> = {
  housing: { icon: HomeIcon, bg: "bg-[#EBF4FD]", iconColor: "text-[#1768A5]" },
  education: { icon: GraduationCap, bg: "bg-[#EDF5FD]", iconColor: "text-[#12345B]" },
  healthcare: { icon: HeartPulse, bg: "bg-[#E8F7F3]", iconColor: "text-[#15966B]" },
  "women-child-welfare": { icon: Users, bg: "bg-[#EBF4FD]", iconColor: "text-[#1768A5]" },
  "agriculture-farmers": { icon: Sprout, bg: "bg-[#FFF6E8]", iconColor: "text-[#D58A26]" },
  "employment-skills": { icon: Briefcase, bg: "bg-[#EDF2F9]", iconColor: "text-[#12345B]" },
  "social-welfare": { icon: ShieldCheck, bg: "bg-[#EBF4FD]", iconColor: "text-[#1768A5]" },
  "financial-assistance": { icon: Wallet, bg: "bg-[#E8F7F3]", iconColor: "text-[#159C8A]" },
  "disability-support": { icon: Accessibility, bg: "bg-[#EDF5FD]", iconColor: "text-[#1768A5]" },
  "senior-citizens": { icon: UserCheck, bg: "bg-[#FFF6E8]", iconColor: "text-[#D58A26]" },
  entrepreneurship: { icon: Building2, bg: "bg-[#EDF2F9]", iconColor: "text-[#12345B]" },
  "other-categories": { icon: Grid, bg: "bg-[#F1F5FA]", iconColor: "text-[#63758A]" },
};

export const HomePage: React.FC = () => {
  const { language, selectedState, user, savedSchemeIds, toggleSaveScheme } = useApp();
  const t = getText(language);
  const navigate = useNavigate();

  const [query, setQuery] = useState("");
  const [stats, setStats] = useState<HomeStats | null>(null);
  const [categories, setCategories] = useState<Category[]>([]);
  const [showAllCats, setShowAllCats] = useState(false);
  const [featuredSchemes, setFeaturedSchemes] = useState<SchemeSummary[]>([]);
  const [recommendations, setRecommendations] = useState<RecommendationItem[]>([]);
  const [updates, setUpdates] = useState<SchemeUpdateItem[]>([]);
  const [slideIdx, setSlideIdx] = useState(0);
  const [saveFeedback, setSaveFeedback] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const loadHome = async () => {
      try {
        const stateParam = encodeURIComponent(selectedState);
        const [st, cats, schRes, upd] = await Promise.all([
          api.get<HomeStats>(`/schemes/stats?state=${stateParam}`),
          api.get<Category[]>(`/schemes/categories?state=${stateParam}`),
          api.get<{ items: SchemeSummary[] }>(
            `/schemes?page_size=6&state=${stateParam}`
          ),
          api.get<SchemeUpdateItem[]>(`/schemes/updates?limit=4&state=${stateParam}`),
        ]);
        if (!active) return;
        setStats(st);
        setCategories(cats);
        setFeaturedSchemes(schRes.items);
        setSlideIdx(0);
        setUpdates(upd);
      } catch {
        // handled cleanly by empty states
      }
    };
    void loadHome();
    return () => {
      active = false;
    };
  }, [selectedState, user]);

  useEffect(() => {
    if (!user) {
      setRecommendations([]);
      return;
    }
    void api
      .get<{ personalized: boolean; items: RecommendationItem[] }>("/citizen/recommendations")
      .then((res) => setRecommendations(res.items || []))
      .catch(() => setRecommendations([]));
  }, [user]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    navigate(`/discover?q=${encodeURIComponent(query.trim())}`);
  };

  const popularChips = [
    { slug: "housing", label: language === "ta" ? "வீட்டுவசதி" : "Housing" },
    { slug: "education", label: language === "ta" ? "கல்வி" : "Education" },
    { slug: "healthcare", label: language === "ta" ? "மருத்துவம்" : "Healthcare" },
    { slug: "women-child-welfare", label: language === "ta" ? "மகளிர் நலன்" : "Women Welfare" },
    { slug: "agriculture-farmers", label: language === "ta" ? "விவசாயிகள்" : "Farmers" },
  ];

  const displayedCategories = showAllCats ? categories : categories.slice(0, 7);

  const usingPersonalized = user && recommendations.length > 0;
  const activeSlides = usingPersonalized
    ? recommendations.map((r) => ({
        scheme: r.scheme,
        note: language === "ta" ? r.explanation_ta : r.explanation_en,
      }))
    : featuredSchemes.map((s) => ({ scheme: s, note: undefined }));

  const currentSlide = activeSlides[slideIdx % Math.max(1, activeSlides.length)];

  const handleSave = async (schemeId: number) => {
    if (!user) {
      navigate("/auth");
      return;
    }
    try {
      await toggleSaveScheme(schemeId);
      setSaveFeedback(null);
    } catch (err) {
      setSaveFeedback(err instanceof Error ? err.message : "Could not save scheme");
    }
  };

  return (
    <div className="space-y-5">
      {/* Row 1: Hero Search Banner + Eligibility Status Card */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-9 relative overflow-hidden rounded-2xl border border-[#DFE8F2] bg-gradient-to-r from-[#EEF5FC] via-[#E5F0FB] to-[#DCEEFF] p-6 sm:p-7 flex flex-col justify-between">
          <div className="hidden md:block absolute right-3 bottom-0 w-[360px] opacity-85 pointer-events-none">
            <SecretariatIllustration className="w-full h-auto" />
          </div>

          <div className="relative z-10 max-w-2xl space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="inline-block text-[11px] font-semibold uppercase tracking-wider text-[#1768A5] bg-white/85 border border-[#DFE8F2] px-2.5 py-0.5 rounded-full">
                {selectedState === "Tamil Nadu" ? t.common.tamilNadu : t.common.allIndia}
              </span>
              <span className="md:hidden text-[11px] font-medium text-[#12345B]">
                {t.home.motto}
              </span>
            </div>

            <h1 className="text-2xl sm:text-[28px] font-bold text-[#12345B] leading-tight">
              {t.home.heroTitle}
            </h1>
            <p className="text-sm text-[#17324F]/90 max-w-xl">{t.home.heroSubtitle}</p>

            <form
              onSubmit={handleSearch}
              className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2 bg-white border border-[#DFE8F2] rounded-xl p-1.5 shadow-xs"
            >
              <div className="flex items-center gap-2 flex-1 px-2">
                <Search className="w-4 h-4 text-[#63758A] shrink-0" />
                <input
                  type="search"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder={t.home.searchPlaceholder}
                  aria-label="Search government schemes"
                  className="w-full py-2 text-sm text-[#17324F] placeholder:text-[#63758A] bg-transparent focus:outline-none"
                />
              </div>
              <button
                type="submit"
                className="inline-flex items-center justify-center gap-1.5 px-5 py-2.5 rounded-lg bg-[#12345B] hover:bg-[#1768A5] text-white text-sm font-semibold transition-colors shrink-0"
              >
                <Search className="w-4 h-4" />
                <span>{t.home.searchButton}</span>
              </button>
            </form>

            <div className="flex flex-wrap items-center gap-2 pt-1">
              <span className="text-xs font-medium text-[#63758A]">{t.home.popular}</span>
              {popularChips.map((chip) => (
                <Link
                  key={chip.slug}
                  to={`/discover?category=${chip.slug}`}
                  className="px-3 py-1 rounded-full bg-white/90 hover:bg-white border border-[#DFE8F2] text-xs font-medium text-[#12345B] transition-colors"
                >
                  {chip.label}
                </Link>
              ))}
            </div>
          </div>

          <div className="hidden md:block absolute right-7 top-6 z-10 text-right">
            <p className="text-xs italic font-semibold text-[#12345B]">{t.home.motto}</p>
            <div className="mt-1 ml-auto w-28 h-1 rounded-full bg-gradient-to-r from-[#D58A26] via-[#FFFFFF] to-[#15966B]" />
          </div>
        </div>

        {/* B. Eligibility Summary Panel */}
        <div className="lg:col-span-3 rounded-2xl border border-[#DFE8F2] bg-white p-5 flex flex-col justify-between bg-gradient-to-br from-white to-[#E8F7F3]/55">
          <div>
            <h2 className="text-base font-bold text-[#12345B]">{t.home.eligibilityCardTitle}</h2>
            <div className="mt-3 flex items-center justify-between gap-3">
              <div className="space-y-1.5">
                {user && stats?.latest_assessment_eligible_count !== null && stats?.latest_assessment_eligible_count !== undefined ? (
                  <div className="flex items-start gap-2">
                    <CheckCircle2 className="w-5 h-5 text-[#15966B] shrink-0 mt-0.5" />
                    <p className="text-sm text-[#17324F]">
                      {t.home.eligibilityEligiblePrefix}{" "}
                      <span className="font-bold text-[#12345B]">
                        {stats.latest_assessment_eligible_count} {t.home.eligibilitySchemesUnit}
                      </span>
                    </p>
                  </div>
                ) : (
                  <p className="text-xs text-[#63758A] leading-relaxed">
                    {t.home.eligibilityGuestText}
                  </p>
                )}
              </div>
              <ClipboardIllustration className="w-16 h-16 shrink-0" />
            </div>
          </div>

          <div className="mt-4">
            {user && stats?.latest_assessment_eligible_count !== null && stats?.latest_assessment_eligible_count !== undefined ? (
              <Link
                to="/eligibility"
                className="w-full inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-lg bg-[#12345B] hover:bg-[#1768A5] text-white text-xs font-semibold transition-colors"
              >
                <span>{t.home.viewMySchemes}</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            ) : (
              <Link
                to="/eligibility"
                className="w-full inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-lg bg-[#12345B] hover:bg-[#1768A5] text-white text-xs font-semibold transition-colors"
              >
                <span>{t.home.startAssessment}</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            )}
          </div>
        </div>
      </section>

      {/* Row 2: C. Information Summary (Real DB Counts Only) */}
      <section className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
        <div className="bg-white border border-[#DFE8F2] rounded-xl p-4 flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-full bg-[#DCEEFF] text-[#1768A5] flex items-center justify-center shrink-0">
            <Users className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xs text-[#63758A]">{t.home.statVerifiedSchemes}</div>
            <div className="text-xl font-bold text-[#12345B]">
              {stats ? stats.verified_schemes_count : "—"}
            </div>
            <div className="text-[11px] text-[#63758A]">{t.home.statVerifiedSub}</div>
          </div>
        </div>

        <div className="bg-white border border-[#DFE8F2] rounded-xl p-4 flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-full bg-[#E8F7F3] text-[#15966B] flex items-center justify-center shrink-0">
            <ClipboardCheck className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xs text-[#63758A]">
              {user && stats && stats.matching_profile_count !== null
                ? t.home.statMatchingProfile
                : t.home.statDepartments}
            </div>
            <div className="text-xl font-bold text-[#12345B]">
              {user && stats && stats.matching_profile_count !== null
                ? stats.matching_profile_count
                : stats?.departments_count ?? "—"}
            </div>
            <div className="text-[11px] text-[#63758A]">
              {user && stats && stats.matching_profile_count !== null
                ? "From latest assessment"
                : "State & Central"}
            </div>
          </div>
        </div>

        <div className="bg-white border border-[#DFE8F2] rounded-xl p-4 flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-full bg-[#FFF6E8] text-[#D58A26] flex items-center justify-center shrink-0">
            <Bookmark className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xs text-[#63758A]">
              {user ? t.home.statSavedSchemes : t.home.statCategories}
            </div>
            <div className="text-xl font-bold text-[#12345B]">
              {user ? stats?.saved_schemes_count ?? 0 : stats?.categories_count ?? "—"}
            </div>
            <div className="text-[11px] text-[#63758A]">
              {user ? "In My Benefits" : "Active welfare areas"}
            </div>
          </div>
        </div>

        <div className="bg-white border border-[#DFE8F2] rounded-xl p-4 flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-full bg-[#E8F7F3] text-[#159C8A] flex items-center justify-center shrink-0">
            <CheckCircle2 className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xs text-[#63758A]">{t.home.statApplications}</div>
            <div className="text-xl font-bold text-[#12345B]">
              {user ? stats?.tracked_applications_count ?? 0 : "0"}
            </div>
            <div className="text-[11px] text-[#63758A]">{t.home.statManualTracker}</div>
          </div>
        </div>
      </section>

      {/* Row 3: D. Categories | E. Recommended / Verified Schemes | F. Compare + G. Latest Updates */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* D. Explore Schemes by Category */}
        <div className="lg:col-span-4 bg-white border border-[#DFE8F2] rounded-2xl p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-base font-bold text-[#12345B]">{t.home.exploreByCategory}</h2>
              <button
                type="button"
                onClick={() => setShowAllCats((prev) => !prev)}
                className="text-xs font-semibold text-[#1768A5] hover:underline inline-flex items-center gap-0.5"
              >
                <span>{showAllCats ? "Show Less" : t.home.viewAll}</span>
                <ArrowRight className="w-3 h-3" />
              </button>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-2 xl:grid-cols-4 gap-2.5">
              {displayedCategories.map((cat) => {
                const style = CATEGORY_STYLES[cat.slug] || CATEGORY_STYLES["other-categories"];
                const Icon = style.icon;
                return (
                  <Link
                    key={cat.id}
                    to={`/discover?category=${cat.slug}`}
                    className={`${style.bg} hover:opacity-90 border border-[#DFE8F2]/80 rounded-xl p-2.5 flex flex-col items-center justify-center text-center gap-2 transition-opacity min-h-[100px] min-w-0`}
                  >
                    <div className="w-9 h-9 rounded-full bg-white flex items-center justify-center shadow-2xs shrink-0">
                      <Icon className={`w-4 h-4 ${style.iconColor}`} />
                    </div>
                    <span className="text-[11px] font-semibold text-[#12345B] leading-tight break-words w-full">
                      {language === "ta" && cat.name_ta ? cat.name_ta : cat.name_en}
                    </span>
                  </Link>
                );
              })}

              {!showAllCats && categories.length > 7 && (
                <button
                  type="button"
                  onClick={() => setShowAllCats(true)}
                  className="bg-[#F1F5FA] hover:bg-[#DCEEFF]/60 border border-[#DFE8F2] rounded-xl p-3 flex flex-col items-center justify-center text-center gap-2 min-h-[100px]"
                >
                  <div className="w-9 h-9 rounded-full bg-white flex items-center justify-center">
                    <Grid className="w-4 h-4 text-[#12345B]" />
                  </div>
                  <span className="text-[11px] font-semibold text-[#12345B]">
                    {t.home.moreCategories}
                  </span>
                </button>
              )}
            </div>
          </div>
        </div>

        {/* E. Recommended / Verified Schemes Panel */}
        <div className="lg:col-span-5 bg-white border border-[#DFE8F2] rounded-2xl p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between gap-2 mb-4">
              <h2 className="text-base font-bold text-[#12345B]">
                {usingPersonalized ? t.home.recommendedTitle : t.home.verifiedCatalogTitle}
              </h2>
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-[#DCEEFF] text-[#12345B] text-[11px] font-semibold">
                <CheckCircle2 className="w-3 h-3 text-[#159C8A]" />
                {t.home.matchedBadge}
              </span>
            </div>

            {currentSlide ? (
              <div className="space-y-3">
                <div className="rounded-xl border border-[#DFE8F2] bg-[#F5F8FC] p-4 space-y-2.5">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-base font-bold text-[#12345B]">
                        {language === "ta" && currentSlide.scheme.tamil_translation?.short_title
                          ? currentSlide.scheme.tamil_translation.short_title
                          : currentSlide.scheme.short_title}
                      </h3>
                      <p className="text-xs text-[#63758A]">
                        {language === "ta" && currentSlide.scheme.department_name_ta
                          ? currentSlide.scheme.department_name_ta
                          : currentSlide.scheme.department_name_en}
                      </p>
                    </div>
                  </div>

                  <p className="text-xs text-[#17324F] leading-relaxed line-clamp-3">
                    {language === "ta" && currentSlide.scheme.tamil_translation?.description
                      ? currentSlide.scheme.tamil_translation.description
                      : currentSlide.scheme.description}
                  </p>

                  <div className="flex flex-wrap gap-1.5">
                    <span className="px-2 py-0.5 rounded bg-white border border-[#DFE8F2] text-[11px] font-medium text-[#12345B]">
                      {language === "ta" && currentSlide.scheme.category_name_ta
                        ? currentSlide.scheme.category_name_ta
                        : currentSlide.scheme.category_name_en}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-white border border-[#DFE8F2] text-[11px] font-medium text-[#63758A]">
                      {currentSlide.scheme.government_level === "central"
                        ? "Central Govt."
                        : "Tamil Nadu Govt."}
                    </span>
                    {currentSlide.scheme.benefit_amount_text && (
                      <span className="px-2 py-0.5 rounded bg-[#E8F7F3] text-[#15966B] text-[11px] font-semibold">
                        {currentSlide.scheme.benefit_amount_text}
                      </span>
                    )}
                  </div>

                  {currentSlide.note && (
                    <p className="text-[11px] text-[#1768A5] bg-white px-2.5 py-1.5 rounded-lg border border-[#DFE8F2]">
                      {currentSlide.note}
                    </p>
                  )}

                  {saveFeedback && (
                    <p className="text-xs text-[#CE4D4D]">{saveFeedback}</p>
                  )}

                  <div className="flex flex-wrap items-center justify-between gap-2 pt-2">
                    <div className="flex items-center gap-2">
                      <Link
                        to={`/schemes/${currentSlide.scheme.slug}`}
                        className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-[#12345B] hover:bg-[#1768A5] text-white text-xs font-semibold"
                      >
                        <span>{t.home.viewDetails}</span>
                        <ArrowRight className="w-3.5 h-3.5" />
                      </Link>
                      <button
                        type="button"
                        onClick={() => void handleSave(currentSlide.scheme.id)}
                        className="inline-flex items-center gap-1 px-3 py-2 rounded-lg border border-[#DFE8F2] bg-white hover:bg-[#DCEEFF]/40 text-xs font-medium text-[#12345B]"
                      >
                        <Bookmark className="w-3.5 h-3.5" />
                        <span>
                          {savedSchemeIds.has(currentSlide.scheme.id)
                            ? t.home.savedScheme
                            : t.home.saveScheme}
                        </span>
                      </button>
                    </div>
                    <span className="text-[11px] text-[#63758A]">
                      {t.common.lastVerified}: {currentSlide.scheme.last_verified_date || "—"}
                    </span>
                  </div>
                </div>
              </div>
            ) : (
              <p className="text-xs text-[#63758A] py-8 text-center">{t.common.loading}</p>
            )}
          </div>

          {activeSlides.length > 1 && (
            <div className="flex items-center justify-center gap-3 mt-3 pt-2">
              <button
                type="button"
                aria-label="Previous scheme"
                onClick={() =>
                  setSlideIdx((i) => (i - 1 + activeSlides.length) % activeSlides.length)
                }
                className="p-1 rounded-md border border-[#DFE8F2] hover:bg-[#F5F8FC]"
              >
                <ChevronLeft className="w-4 h-4 text-[#12345B]" />
              </button>
              <div className="flex items-center gap-1.5">
                {activeSlides.map((_, idx) => (
                  <button
                    key={idx}
                    type="button"
                    aria-label={`Show scheme ${idx + 1}`}
                    onClick={() => setSlideIdx(idx)}
                    className={`w-2 h-2 rounded-full transition-colors ${
                      idx === slideIdx % activeSlides.length ? "bg-[#1768A5]" : "bg-[#DFE8F2]"
                    }`}
                  />
                ))}
              </div>
              <button
                type="button"
                aria-label="Next scheme"
                onClick={() => setSlideIdx((i) => (i + 1) % activeSlides.length)}
                className="p-1 rounded-md border border-[#DFE8F2] hover:bg-[#F5F8FC]"
              >
                <ChevronRight className="w-4 h-4 text-[#12345B]" />
              </button>
            </div>
          )}
        </div>

        {/* F. Scheme Comparison & G. Latest Updates */}
        <div className="lg:col-span-3 flex flex-col gap-4">
          <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 flex items-center justify-between gap-3">
            <div className="space-y-2">
              <h2 className="text-base font-bold text-[#12345B]">{t.home.compareTitle}</h2>
              <p className="text-xs text-[#63758A]">{t.home.compareSubtitle}</p>
              <Link
                to="/compare"
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-[#12345B] hover:bg-[#1768A5] text-white text-xs font-semibold"
              >
                <span>{t.home.compareNow}</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
            <ScaleIllustration className="w-16 h-16 shrink-0" />
          </div>

          <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 flex-1">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-base font-bold text-[#12345B]">{t.home.latestUpdatesTitle}</h2>
              <Link
                to="/updates"
                className="text-xs font-semibold text-[#1768A5] hover:underline inline-flex items-center gap-0.5"
              >
                <span>{t.home.viewAll}</span>
                <ArrowRight className="w-3 h-3" />
              </Link>
            </div>

            <ul className="divide-y divide-[#DFE8F2]">
              {updates.slice(0, 3).map((u) => (
                <li key={u.id} className="py-2.5 flex items-start justify-between gap-2 text-xs">
                  <div className="flex items-start gap-2 min-w-0">
                    <Megaphone className="w-3.5 h-3.5 text-[#1768A5] shrink-0 mt-0.5" />
                    <div className="min-w-0">
                      <Link
                        to="/updates"
                        className="font-medium text-[#17324F] hover:text-[#1768A5] block truncate"
                      >
                        {language === "ta" && u.title_ta ? u.title_ta : u.title_en}
                      </Link>
                      <span className="text-[11px] text-[#63758A] block truncate">
                        {u.department_name}
                      </span>
                    </div>
                  </div>
                  <span className="text-[11px] text-[#63758A] shrink-0">
                    {u.verified_date || u.published_date}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* Row 4: H. Bottom Action Sections */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 flex items-center gap-4">
          <ClipboardIllustration className="w-14 h-14 shrink-0" />
          <div className="space-y-1.5">
            <h3 className="text-sm font-bold text-[#12345B]">
              {t.home.bottomCheckEligibilityTitle}
            </h3>
            <p className="text-xs text-[#63758A]">{t.home.bottomCheckEligibilityDesc}</p>
            <Link
              to="/eligibility"
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#12345B] hover:bg-[#1768A5] text-white text-xs font-semibold"
            >
              <span>{t.home.startAssessment}</span>
              <ArrowRight className="w-3 h-3" />
            </Link>
          </div>
        </div>

        <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 flex items-center gap-4">
          <div className="w-14 h-14 rounded-full bg-[#DCEEFF] text-[#1768A5] flex items-center justify-center shrink-0">
            <FileSearch className="w-7 h-7" />
          </div>
          <div className="space-y-1.5">
            <h3 className="text-sm font-bold text-[#12345B]">{t.home.bottomTrackTitle}</h3>
            <p className="text-xs text-[#63758A]">{t.home.bottomTrackDesc}</p>
            <Link
              to="/my-benefits?tab=applications"
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#12345B] hover:bg-[#1768A5] text-white text-xs font-semibold"
            >
              <span>{t.home.trackStatusBtn}</span>
              <ArrowRight className="w-3 h-3" />
            </Link>
          </div>
        </div>

        <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 flex items-center gap-4">
          <div className="w-14 h-14 rounded-full bg-[#E8F7F3] text-[#159C8A] flex items-center justify-center shrink-0">
            <Headset className="w-7 h-7" />
          </div>
          <div className="space-y-1.5">
            <h3 className="text-sm font-bold text-[#12345B]">{t.home.bottomHelpTitle}</h3>
            <p className="text-xs text-[#63758A]">{t.home.bottomHelpDesc}</p>
            <Link
              to="/support"
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#12345B] hover:bg-[#1768A5] text-white text-xs font-semibold"
            >
              <span>{t.home.contactUsBtn}</span>
              <ArrowRight className="w-3 h-3" />
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
};
