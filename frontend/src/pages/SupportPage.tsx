import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { AlertCircle, HelpCircle, Mail, Search } from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../contexts/AppContext";
import { getText } from "../translations/dictionary";
import { SchemeSummary } from "../types";

interface Article {
  id: number;
  slug: string;
  category: string;
  title_en: string;
  title_ta: string;
  body_en: string;
  body_ta: string;
  is_faq: boolean;
}

export const SupportPage: React.FC = () => {
  const { language, user } = useApp();
  const t = getText(language);
  const [searchParams] = useSearchParams();

  const [articleQuery, setArticleQuery] = useState("");
  const [articles, setArticles] = useState<Article[]>([]);
  const [schemes, setSchemes] = useState<SchemeSummary[]>([]);

  // Report form
  const [reportSchemeId, setReportSchemeId] = useState(searchParams.get("reportSchemeId") || "");
  const [reportType, setReportType] = useState("outdated_info");
  const [reportUrl, setReportUrl] = useState("");
  const [reportDesc, setReportDesc] = useState("");
  const [reportMsg, setReportMsg] = useState<string | null>(null);

  // Contact form
  const [name, setName] = useState(user?.full_name || "");
  const [email, setEmail] = useState(user?.email || "");
  const [topic, setTopic] = useState("Scheme Information Query");
  const [message, setMessage] = useState("");
  const [contactMsg, setContactMsg] = useState<string | null>(null);

  useEffect(() => {
    void api
      .get<Article[]>(`/support/articles?q=${encodeURIComponent(articleQuery)}`)
      .then(setArticles);
  }, [articleQuery]);

  useEffect(() => {
    void api
      .get<{ items: SchemeSummary[] }>("/schemes?page_size=50")
      .then((res) => setSchemes(res.items));
  }, []);

  const handleReportSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/support/reports", {
      scheme_id: reportSchemeId ? Number(reportSchemeId) : null,
      report_type: reportType,
      description: reportDesc,
      reported_url: reportUrl || null,
    });
    setReportDesc("");
    setReportUrl("");
    setReportMsg("Thank you. Your report has been logged for administrator review.");
  };

  const handleContactSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/support/requests", { name, email, topic, message });
    setMessage("");
    setContactMsg("Your support message has been submitted.");
  };

  return (
    <div className="space-y-5">
      {/* Help Articles & FAQs */}
      <section className="bg-white border border-[#DFE8F2] rounded-2xl p-6 space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <HelpCircle className="w-5 h-5 text-[#1768A5]" />
            <h1 className="text-xl font-bold text-[#12345B]">{t.support.faqTitle}</h1>
          </div>
          <div className="relative w-full md:w-72">
            <Search className="w-4 h-4 text-[#63758A] absolute left-3 top-2.5" />
            <input
              type="search"
              value={articleQuery}
              onChange={(e) => setArticleQuery(e.target.value)}
              placeholder="Search help articles..."
              className="w-full pl-9 pr-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC] text-xs"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {articles.map((a) => (
            <article key={a.id} className="bg-[#F5F8FC] border border-[#DFE8F2] rounded-xl p-4 space-y-1.5">
              <span className="text-[10px] font-semibold uppercase tracking-wider text-[#1768A5]">
                {a.category}
              </span>
              <h2 className="text-sm font-bold text-[#12345B]">
                {language === "ta" && a.title_ta ? a.title_ta : a.title_en}
              </h2>
              <p className="text-xs text-[#17324F] leading-relaxed">
                {language === "ta" && a.body_ta ? a.body_ta : a.body_en}
              </p>
            </article>
          ))}
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Report Incorrect Information / Broken Link */}
        <section className="bg-white border border-[#DFE8F2] rounded-2xl p-6 space-y-3">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-5 h-5 text-[#D58A26]" />
            <h2 className="text-base font-bold text-[#12345B]">{t.support.reportTitle}</h2>
          </div>
          {reportMsg && (
            <div className="text-xs text-[#15966B] bg-[#E8F7F3] px-3 py-2 rounded-lg">
              {reportMsg}
            </div>
          )}
          <form onSubmit={handleReportSubmit} className="space-y-3 text-xs">
            <select
              aria-label="Select scheme"
              value={reportSchemeId}
              onChange={(e) => setReportSchemeId(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            >
              <option value="">Related Scheme (Optional)</option>
              {schemes.map((s) => (
                <option key={s.id} value={String(s.id)}>
                  {s.short_title}
                </option>
              ))}
            </select>
            <select
              aria-label="Issue type"
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            >
              <option value="outdated_info">Outdated Scheme Information</option>
              <option value="broken_link">Broken Official Link</option>
              <option value="incorrect_eligibility">Incorrect Eligibility Rule</option>
              <option value="translation_issue">Tamil Translation Issue</option>
              <option value="other">Other</option>
            </select>
            <input
              type="url"
              value={reportUrl}
              onChange={(e) => setReportUrl(e.target.value)}
              placeholder="Affected URL (optional)"
              className="w-full px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            />
            <textarea
              required
              minLength={10}
              rows={3}
              value={reportDesc}
              onChange={(e) => setReportDesc(e.target.value)}
              placeholder="Describe what needs correction or verification..."
              className="w-full px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            />
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-[#12345B] text-white font-semibold"
            >
              {t.support.submitReport}
            </button>
          </form>
        </section>

        {/* Contact Support */}
        <section className="bg-white border border-[#DFE8F2] rounded-2xl p-6 space-y-3">
          <div className="flex items-center gap-2">
            <Mail className="w-5 h-5 text-[#159C8A]" />
            <h2 className="text-base font-bold text-[#12345B]">{t.support.contactTitle}</h2>
          </div>
          {contactMsg && (
            <div className="text-xs text-[#15966B] bg-[#E8F7F3] px-3 py-2 rounded-lg">
              {contactMsg}
            </div>
          )}
          <form onSubmit={handleContactSubmit} className="space-y-3 text-xs">
            <input
              required
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Your Name"
              className="w-full px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            />
            <input
              required
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Email Address"
              className="w-full px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            />
            <input
              required
              type="text"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="Topic"
              className="w-full px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            />
            <textarea
              required
              minLength={10}
              rows={3}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              placeholder="How can we help?"
              className="w-full px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
            />
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-[#159C8A] text-white font-semibold"
            >
              {t.support.submitSupport}
            </button>
          </form>
        </section>
      </div>
    </div>
  );
};
