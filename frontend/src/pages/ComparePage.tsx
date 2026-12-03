import React, { useEffect, useState } from "react";
import { Download, Plus, Scale, X } from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../contexts/AppContext";
import { getText } from "../translations/dictionary";
import { SchemeSummary } from "../types";

interface ComparisonData {
  schemes: SchemeSummary[];
  comparison_matrix: {
    attribute: string;
    differs: boolean;
    values: (string | string[])[];
  }[];
  neutrality_note: string;
}

export const ComparePage: React.FC = () => {
  const { language, compareIds, toggleCompareId, clearCompareIds } = useApp();
  const t = getText(language);

  const [allSchemes, setAllSchemes] = useState<SchemeSummary[]>([]);
  const [comparison, setComparison] = useState<ComparisonData | null>(null);
  const [selectedToAdd, setSelectedToAdd] = useState<string>("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    void api
      .get<{ items: SchemeSummary[] }>("/schemes?page_size=50")
      .then((res) => setAllSchemes(res.items));
  }, []);

  useEffect(() => {
    if (compareIds.length < 2) {
      setComparison(null);
      return;
    }
    setLoading(true);
    void api
      .post<ComparisonData>("/schemes/compare", {
        scheme_ids: compareIds,
        save_comparison: false,
      })
      .then((data) => setComparison(data))
      .finally(() => setLoading(false));
  }, [compareIds]);

  const handleAdd = () => {
    const idNum = Number(selectedToAdd);
    if (idNum && !compareIds.includes(idNum)) {
      toggleCompareId(idNum);
      setSelectedToAdd("");
    }
  };

  const handleExportPdf = async () => {
    if (compareIds.length < 2) return;
    const blob = await api.downloadBlob("/schemes/compare/export-pdf", {
      scheme_ids: compareIds,
      save_comparison: false,
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "urimaiq-scheme-comparison.pdf";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5">
      <div className="bg-white border border-[#DFE8F2] rounded-2xl p-6 space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold text-[#12345B] flex items-center gap-2">
              <Scale className="w-5 h-5 text-[#1768A5]" />
              <span>{t.compare.title}</span>
            </h1>
            <p className="text-xs text-[#63758A] mt-0.5">{t.compare.subtitle}</p>
          </div>
          {compareIds.length >= 2 && (
            <button
              type="button"
              onClick={() => void handleExportPdf()}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#12345B] hover:bg-[#1768A5] text-white text-xs font-semibold"
            >
              <Download className="w-4 h-4" />
              <span>{t.compare.exportPdf}</span>
            </button>
          )}
        </div>

        {/* Selector */}
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label={t.compare.selectPrompt}
            value={selectedToAdd}
            onChange={(e) => setSelectedToAdd(e.target.value)}
            className="px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC] text-xs min-w-[260px]"
          >
            <option value="">{t.compare.selectPrompt}</option>
            {allSchemes.map((s) => (
              <option key={s.id} value={String(s.id)} disabled={compareIds.includes(s.id)}>
                {language === "ta" && s.tamil_translation?.short_title
                  ? s.tamil_translation.short_title
                  : s.short_title}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={handleAdd}
            className="inline-flex items-center gap-1 px-3 py-2 rounded-lg bg-[#1768A5] text-white text-xs font-semibold"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Add</span>
          </button>

          {compareIds.map((id) => {
            const found = allSchemes.find((s) => s.id === id);
            return (
              <span
                key={id}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-[#DCEEFF] text-[#12345B] text-xs font-medium"
              >
                <span>{found?.short_title || `Scheme #${id}`}</span>
                <button
                  type="button"
                  aria-label="Remove scheme from comparison"
                  onClick={() => toggleCompareId(id)}
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              </span>
            );
          })}

          {compareIds.length > 0 && (
            <button
              type="button"
              onClick={clearCompareIds}
              className="text-xs text-[#63758A] hover:text-[#CE4D4D] underline"
            >
              Clear all
            </button>
          )}
        </div>
      </div>

      {loading ? (
        <div className="bg-white border border-[#DFE8F2] rounded-2xl p-8 text-center text-sm text-[#63758A]">
          {t.common.loading}
        </div>
      ) : comparison ? (
        <div className="bg-white border border-[#DFE8F2] rounded-2xl overflow-hidden">
          <div className="px-5 py-3 bg-[#F5F8FC] border-b border-[#DFE8F2] text-xs text-[#63758A]">
            {comparison.neutrality_note}
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-[#12345B] text-white">
                  <th className="p-3.5 font-semibold w-48">{t.compare.attribute}</th>
                  {comparison.schemes.map((s) => (
                    <th key={s.id} className="p-3.5 font-semibold min-w-[220px]">
                      {language === "ta" && s.tamil_translation?.short_title
                        ? s.tamil_translation.short_title
                        : s.short_title}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-[#DFE8F2]">
                {comparison.comparison_matrix.map((row) => (
                  <tr
                    key={row.attribute}
                    className={row.differs ? "bg-[#F5F8FC]/70" : "bg-white"}
                  >
                    <td className="p-3.5 font-semibold text-[#12345B] align-top">
                      <div>{row.attribute}</div>
                      {row.differs && (
                        <span className="inline-block mt-1 px-1.5 py-0.5 rounded bg-[#DCEEFF] text-[#1768A5] text-[10px]">
                          {t.compare.differsTag}
                        </span>
                      )}
                    </td>
                    {row.values.map((val, idx) => (
                      <td key={idx} className="p-3.5 text-[#17324F] align-top leading-relaxed">
                        {Array.isArray(val) ? (
                          <ul className="list-disc pl-4 space-y-0.5">
                            {val.map((v) => (
                              <li key={v}>{v}</li>
                            ))}
                          </ul>
                        ) : String(val).startsWith("http") ? (
                          <a
                            href={String(val)}
                            target="_blank"
                            rel="noreferrer"
                            className="text-[#1768A5] hover:underline break-all"
                          >
                            {String(val)}
                          </a>
                        ) : (
                          String(val)
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="bg-white border border-[#DFE8F2] rounded-2xl p-10 text-center text-sm text-[#63758A]">
          Select at least 2 verified schemes above (or click Compare on any scheme card) to view a side-by-side comparison.
        </div>
      )}
    </div>
  );
};
