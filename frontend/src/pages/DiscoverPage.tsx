import React, { useCallback, useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { BookmarkPlus, Filter, RotateCcw, Search, Trash2 } from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../contexts/AppContext";
import { getText } from "../translations/dictionary";
import { Category, Department, SchemeSummary } from "../types";
import { SchemeCard } from "../components/SchemeCard";

interface SearchResponse {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  items: SchemeSummary[];
}

export const DiscoverPage: React.FC = () => {
  const { language, selectedState, user } = useApp();
  const t = getText(language);
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  const [query, setQuery] = useState(searchParams.get("q") || "");
  const [category, setCategory] = useState(searchParams.get("category") || "");
  const [level, setLevel] = useState(searchParams.get("level") || "");
  const [stateFilter, setStateFilter] = useState(searchParams.get("state") ?? selectedState);
  const [occupation, setOccupation] = useState(searchParams.get("occupation") || "");
  const [ageGroup, setAgeGroup] = useState(searchParams.get("age_group") || "");
  const [incomeMax, setIncomeMax] = useState(searchParams.get("income_max") || "");
  const [sortBy, setSortBy] = useState(searchParams.get("sort_by") || "relevance");
  const [page, setPage] = useState(1);

  const [categories, setCategories] = useState<Category[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [departmentId, setDepartmentId] = useState("");
  const [results, setResults] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [suggestions, setSuggestions] = useState<{ slug: string; title_en: string; title_ta: string }[]>([]);
  const [recentHistory, setRecentHistory] = useState<string[]>([]);
  const [savedSearches, setSavedSearches] = useState<
    { id: number; label: string; query_text: string; filters: Record<string, string> }[]
  >([]);
  const [saveMessage, setSaveMessage] = useState<string | null>(null);

  useEffect(() => {
    void Promise.all([
      api.get<Category[]>("/schemes/categories"),
      api.get<Department[]>("/schemes/departments"),
    ]).then(([c, d]) => {
      setCategories(c);
      setDepartments(d);
    });
  }, []);

  const loadSavedSearches = useCallback(async () => {
    if (!user) {
      setSavedSearches([]);
      return;
    }
    try {
      const rows = await api.get<typeof savedSearches>("/citizen/saved-searches");
      setSavedSearches(rows);
    } catch {
      setSavedSearches([]);
    }
  }, [user]);

  useEffect(() => {
    void loadSavedSearches();
  }, [loadSavedSearches]);

  useEffect(() => {
    const catParam = searchParams.get("category") || "";
    const qParam = searchParams.get("q") || "";
    setCategory(catParam);
    setQuery(qParam);
  }, [searchParams]);

  useEffect(() => {
    setStateFilter(selectedState);
    setPage(1);
  }, [selectedState]);

  const runSearch = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (query.trim()) params.set("q", query.trim());
      if (category) params.set("category", category);
      if (level) params.set("government_level", level);
      if (stateFilter) params.set("state", stateFilter);
      if (departmentId) params.set("department_id", departmentId);
      if (occupation) params.set("occupation", occupation);
      if (ageGroup) params.set("age_group", ageGroup);
      if (incomeMax) params.set("income_max", incomeMax);
      params.set("sort_by", sortBy);
      params.set("language", language);
      params.set("page", String(page));
      params.set("page_size", "9");

      const data = await api.get<SearchResponse>(`/schemes?${params.toString()}`);
      setResults(data);
    } finally {
      setLoading(false);
    }
  }, [ageGroup, category, departmentId, incomeMax, language, level, occupation, page, query, sortBy, stateFilter]);

  useEffect(() => {
    void runSearch();
  }, [runSearch]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void api
        .get<{ suggestions: typeof suggestions; recent_history: string[] }>(
          `/schemes/suggestions?q=${encodeURIComponent(query)}`
        )
        .then((res) => {
          setSuggestions(res.suggestions);
          setRecentHistory(res.recent_history);
        })
        .catch(() => {});
    }, 200);
    return () => clearTimeout(timer);
  }, [query]);

  const clearFilters = () => {
    setQuery("");
    setCategory("");
    setLevel("");
    setStateFilter("");
    setDepartmentId("");
    setOccupation("");
    setAgeGroup("");
    setIncomeMax("");
    setSortBy("relevance");
    setPage(1);
    setSearchParams({});
  };

  const handleSaveCurrentSearch = async () => {
    if (!user) {
      navigate("/auth");
      return;
    }
    const label = query.trim() || category || "Saved Filter";
    await api.post("/citizen/saved-searches", {
      label,
      query_text: query.trim(),
      filters: { category, level, state: stateFilter, occupation },
    });
    setSaveMessage("Search saved to your workspace.");
    await loadSavedSearches();
  };

  return (
    <div className="space-y-5">
      <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold text-[#12345B]">{t.discover.title}</h1>
            <p className="text-xs text-[#63758A] mt-0.5">{t.discover.subtitle}</p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => void handleSaveCurrentSearch()}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#DFE8F2] hover:bg-[#F5F8FC] text-xs font-medium text-[#12345B]"
            >
              <BookmarkPlus className="w-3.5 h-3.5 text-[#1768A5]" />
              <span>{t.discover.saveSearch}</span>
            </button>
            <button
              type="button"
              onClick={clearFilters}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#DFE8F2] hover:bg-[#F5F8FC] text-xs font-medium text-[#63758A]"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>{t.common.clearFilters}</span>
            </button>
          </div>
        </div>

        {saveMessage && (
          <div className="text-xs text-[#15966B] bg-[#E8F7F3] px-3 py-2 rounded-lg">
            {saveMessage}
          </div>
        )}

        {/* Search Input */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setPage(1);
            void runSearch();
          }}
          className="flex flex-col sm:flex-row gap-2"
        >
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-[#63758A] absolute left-3 top-3" />
            <input
              type="search"
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setPage(1);
              }}
              placeholder={t.home.searchPlaceholder}
              className="w-full pl-9 pr-3 py-2.5 rounded-xl border border-[#DFE8F2] bg-[#F5F8FC] text-sm focus:bg-white"
            />
          </div>
          <button
            type="submit"
            className="px-5 py-2.5 rounded-xl bg-[#12345B] hover:bg-[#1768A5] text-white text-sm font-semibold"
          >
            {t.home.searchButton}
          </button>
        </form>

        {/* Suggestions & History Chips */}
        <div className="flex flex-wrap items-center gap-2 text-xs">
          {recentHistory.length > 0 && (
            <>
              <span className="text-[#63758A] font-medium">{t.discover.recentSearches}:</span>
              {recentHistory.map((h) => (
                <button
                  key={h}
                  type="button"
                  onClick={() => {
                    setQuery(h);
                    setPage(1);
                  }}
                  className="px-2.5 py-0.5 rounded-full bg-[#F5F8FC] border border-[#DFE8F2] text-[#17324F] hover:bg-[#DCEEFF]"
                >
                  {h}
                </button>
              ))}
            </>
          )}
          {suggestions.slice(0, 4).map((s) => (
            <button
              key={s.slug}
              type="button"
              onClick={() => navigate(`/schemes/${s.slug}`)}
              className="px-2.5 py-0.5 rounded-full bg-[#DCEEFF]/60 text-[#12345B] hover:bg-[#DCEEFF]"
            >
              {language === "ta" && s.title_ta ? s.title_ta : s.title_en}
            </button>
          ))}
        </div>

        {/* Horizontal Filter Bar (No left sidebar) */}
        <div className="pt-3 border-t border-[#DFE8F2]">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-[#12345B] mb-2.5">
            <Filter className="w-3.5 h-3.5 text-[#1768A5]" />
            <span>{t.discover.filters}</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 lg:grid-cols-8 gap-2.5 text-xs">
            <select
              aria-label={t.discover.category}
              value={category}
              onChange={(e) => {
                setCategory(e.target.value);
                setPage(1);
              }}
              className="px-2.5 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            >
              <option value="">{t.discover.category}: {t.discover.allOption}</option>
              {categories.map((c) => (
                <option key={c.id} value={c.slug}>
                  {language === "ta" ? c.name_ta : c.name_en} ({c.scheme_count})
                </option>
              ))}
            </select>

            <select
              aria-label={t.discover.level}
              value={level}
              onChange={(e) => {
                setLevel(e.target.value);
                setPage(1);
              }}
              className="px-2.5 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            >
              <option value="">{t.discover.level}: {t.discover.allOption}</option>
              <option value="state">Tamil Nadu State</option>
              <option value="central">Central Government</option>
            </select>

            <select
              aria-label={t.discover.state}
              value={stateFilter}
              onChange={(e) => {
                setStateFilter(e.target.value);
                setPage(1);
              }}
              className="px-2.5 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            >
              <option value="">{t.discover.state}: {t.discover.allOption}</option>
              <option value="Tamil Nadu">{t.common.tamilNadu}</option>
              <option value="All India">{t.common.allIndia}</option>
            </select>

            <select
              aria-label="Department filter"
              value={departmentId}
              onChange={(e) => {
                setDepartmentId(e.target.value);
                setPage(1);
              }}
              className="px-2.5 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            >
              <option value="">Department: {t.discover.allOption}</option>
              {departments.map((d) => (
                <option key={d.id} value={String(d.id)}>
                  {language === "ta" && d.name_ta ? d.name_ta : d.name_en}
                </option>
              ))}
            </select>

            <select
              aria-label={t.discover.occupation}
              value={occupation}
              onChange={(e) => {
                setOccupation(e.target.value);
                setPage(1);
              }}
              className="px-2.5 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            >
              <option value="">{t.discover.occupation}: {t.discover.allOption}</option>
              <option value="student">Student</option>
              <option value="farmer">Farmer</option>
              <option value="entrepreneur">Entrepreneur</option>
              <option value="unemployed">Unemployed Youth</option>
              <option value="woman">Women</option>
            </select>

            <select
              aria-label={t.discover.ageGroup}
              value={ageGroup}
              onChange={(e) => {
                setAgeGroup(e.target.value);
                setPage(1);
              }}
              className="px-2.5 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            >
              <option value="">{t.discover.ageGroup}: {t.discover.allOption}</option>
              <option value="youth">Youth / Students</option>
              <option value="senior">Senior Citizens (60+)</option>
            </select>

            <input
              type="number"
              min={0}
              value={incomeMax}
              onChange={(e) => {
                setIncomeMax(e.target.value);
                setPage(1);
              }}
              placeholder={t.discover.incomeMax}
              aria-label={t.discover.incomeMax}
              className="px-2.5 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            />

            <select
              aria-label={t.discover.sortBy}
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="px-2.5 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            >
              <option value="relevance">{t.discover.sortBy}: {t.discover.relevance}</option>
              <option value="recent">{t.discover.sortBy}: {t.discover.recent}</option>
              <option value="alphabetical">{t.discover.sortBy}: {t.discover.alphabetical}</option>
            </select>
          </div>
        </div>

        {/* Saved Searches */}
        {savedSearches.length > 0 && (
          <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-[#DFE8F2] text-xs">
            <span className="font-semibold text-[#12345B]">{t.discover.savedSearches}:</span>
            {savedSearches.map((ss) => (
              <div
                key={ss.id}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-[#E8F7F3] text-[#12345B]"
              >
                <button
                  type="button"
                  onClick={() => {
                    setQuery(ss.query_text || "");
                    setCategory(ss.filters?.category || "");
                    setLevel(ss.filters?.level || "");
                    setOccupation(ss.filters?.occupation || "");
                    setPage(1);
                  }}
                  className="hover:underline"
                >
                  {ss.label}
                </button>
                <button
                  type="button"
                  aria-label="Delete saved search"
                  onClick={() =>
                    void api.del(`/citizen/saved-searches/${ss.id}`).then(loadSavedSearches)
                  }
                  className="text-[#63758A] hover:text-[#CE4D4D]"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Results Header */}
      <div className="flex items-center justify-between text-xs text-[#63758A]">
        <span>
          {results ? `${results.total} verified scheme(s) found` : t.common.loading}
        </span>
        <span>{t.common.disclaimer}</span>
      </div>

      {/* Results Grid */}
      {loading ? (
        <div className="bg-white border border-[#DFE8F2] rounded-xl p-10 text-center text-sm text-[#63758A]">
          {t.common.loading}
        </div>
      ) : results && results.items.length > 0 ? (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {results.items.map((scheme) => (
              <SchemeCard
                key={scheme.id}
                scheme={scheme}
                onAuthRequired={() => navigate("/auth")}
              />
            ))}
          </div>

          {results.total_pages > 1 && (
            <div className="flex items-center justify-center gap-2 pt-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="px-3 py-1.5 rounded-lg border border-[#DFE8F2] bg-white text-xs disabled:opacity-50"
              >
                Previous
              </button>
              <span className="text-xs text-[#63758A]">
                Page {results.page} of {results.total_pages}
              </span>
              <button
                type="button"
                disabled={page >= results.total_pages}
                onClick={() => setPage((p) => p + 1)}
                className="px-3 py-1.5 rounded-lg border border-[#DFE8F2] bg-white text-xs disabled:opacity-50"
              >
                Next
              </button>
            </div>
          )}
        </>
      ) : (
        <div className="bg-white border border-[#DFE8F2] rounded-xl p-10 text-center space-y-3">
          <p className="text-sm text-[#17324F] font-medium">{t.common.noResults}</p>
          <button
            type="button"
            onClick={clearFilters}
            className="px-4 py-2 rounded-lg bg-[#12345B] text-white text-xs font-semibold"
          >
            {t.common.clearFilters}
          </button>
        </div>
      )}
    </div>
  );
};
