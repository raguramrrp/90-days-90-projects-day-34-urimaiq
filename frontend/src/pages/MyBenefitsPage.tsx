import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  Download,
  ExternalLink,
  FileUp,
  Plus,
  Trash2,
} from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../contexts/AppContext";
import { getText } from "../translations/dictionary";
import { ApplicationRecord, SchemeSummary } from "../types";
import { SchemeCard } from "../components/SchemeCard";

interface DashboardPayload {
  saved_schemes: { saved_at: string; notes: string; scheme: SchemeSummary }[];
  assessments: { id: number; created_at: string; summary: Record<string, number> }[];
  recommendations: {
    scheme: SchemeSummary;
    relevance_score: number;
    explanation_en: string;
    explanation_ta: string;
  }[];
  viewed_schemes: { last_viewed_at: string; scheme: SchemeSummary }[];
  applications_count: number;
  pending_documents: {
    scheme_id: number;
    scheme_title: string;
    scheme_document_id: number;
    document_name_en: string;
    document_name_ta: string;
    status: string;
  }[];
  verified_deadlines: {
    scheme_id: number;
    scheme_title: string;
    application_end_date: string;
    official_information_url: string;
  }[];
}

const APP_STATUSES = [
  "not_started",
  "preparing_documents",
  "ready_to_apply",
  "submitted",
  "under_review",
  "additional_info_requested",
  "approved",
  "rejected",
  "closed",
];

export const MyBenefitsPage: React.FC = () => {
  const { language, user, refreshUser, signOut } = useApp();
  const t = getText(language);
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = searchParams.get("tab") || "saved";

  const [tab, setTab] = useState(initialTab);
  const [dashboard, setDashboard] = useState<DashboardPayload | null>(null);
  const [applications, setApplications] = useState<ApplicationRecord[]>([]);
  const [allSchemes, setAllSchemes] = useState<SchemeSummary[]>([]);
  const [newAppSchemeId, setNewAppSchemeId] = useState("");
  const [newAppRef, setNewAppRef] = useState("");
  const [newAppNotes, setNewAppNotes] = useState("");
  const [newAppNext, setNewAppNext] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  // Profile state
  const [occupation, setOccupation] = useState("");
  const [age, setAge] = useState("");
  const [district, setDistrict] = useState("");
  const [annualIncome, setAnnualIncome] = useState("");
  const [consentProfile, setConsentProfile] = useState(true);
  const [consentPers, setConsentPers] = useState(true);
  const [consentAssess, setConsentAssess] = useState(true);

  useEffect(() => {
    setTab(searchParams.get("tab") || "saved");
  }, [searchParams]);

  const loadData = useCallback(async () => {
    if (!user) return;
    const [dash, apps, sch] = await Promise.all([
      api.get<DashboardPayload>("/citizen/dashboard"),
      api.get<ApplicationRecord[]>("/citizen/applications"),
      api.get<{ items: SchemeSummary[] }>("/schemes?page_size=50"),
    ]);
    setDashboard(dash);
    setApplications(apps);
    setAllSchemes(sch.items);
  }, [user]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  useEffect(() => {
    if (user?.profile) {
      setOccupation(user.profile.occupation || "");
      setAge(user.profile.age !== null ? String(user.profile.age) : "");
      setDistrict(user.profile.district || "");
      setAnnualIncome(
        user.profile.annual_income !== null ? String(user.profile.annual_income) : ""
      );
      setConsentProfile(user.profile.consent_save_profile);
      setConsentPers(user.profile.consent_personalization);
      setConsentAssess(user.profile.consent_save_assessments);
    }
  }, [user]);

  if (!user) {
    return (
      <div className="bg-white border border-[#DFE8F2] rounded-2xl p-10 text-center space-y-4 max-w-xl mx-auto my-6">
        <h1 className="text-xl font-bold text-[#12345B]">{t.myBenefits.title}</h1>
        <p className="text-sm text-[#63758A]">{t.myBenefits.signInPrompt}</p>
        <Link
          to="/auth"
          className="inline-block px-5 py-2.5 rounded-lg bg-[#12345B] text-white text-xs font-semibold"
        >
          {t.auth.signIn} / {t.auth.register}
        </Link>
      </div>
    );
  }

  const switchTab = (next: string) => {
    setTab(next);
    setSearchParams({ tab: next });
  };

  const handleCreateApp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newAppSchemeId) return;
    await api.post("/citizen/applications", {
      scheme_id: Number(newAppSchemeId),
      application_reference: newAppRef || null,
      status: "preparing_documents",
      notes: newAppNotes,
      next_action: newAppNext,
    });
    setNewAppSchemeId("");
    setNewAppRef("");
    setNewAppNotes("");
    setNewAppNext("");
    setStatusMsg("Manual application record added.");
    await loadData();
  };

  const handleUpdateStatus = async (appId: number, statusVal: string) => {
    await api.patch(`/citizen/applications/${appId}`, { status: statusVal });
    await loadData();
  };

  const handleUploadFile = async (appId: number, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    await api.post(`/citizen/applications/${appId}/documents`, fd);
    setStatusMsg("Document attached and text extracted for personal reference.");
    await loadData();
  };

  const handleDeleteAttachment = async (appId: number, docId: number) => {
    await api.del(`/citizen/applications/${appId}/documents/${docId}`);
    await loadData();
  };

  const handleUpdateChecklist = async (schemeId: number, docId: number, st: string) => {
    await api.put("/citizen/checklists", {
      scheme_id: schemeId,
      scheme_document_id: docId,
      status: st,
    });
    await loadData();
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.put("/auth/profile", {
      occupation: occupation || null,
      age: age ? Number(age) : null,
      district: district || null,
      annual_income: annualIncome ? Number(annualIncome) : null,
      consent_save_profile: consentProfile,
      consent_personalization: consentPers,
      consent_save_assessments: consentAssess,
    });
    await refreshUser();
    setStatusMsg("Profile and privacy preferences updated.");
    await loadData();
  };

  const handleExportData = async () => {
    const data = await api.get<Record<string, unknown>>("/auth/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "urimaiq-personal-export.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDeleteAccount = async () => {
    if (!window.confirm("Permanently delete your account and personal records?")) return;
    await api.del("/auth/me");
    signOut();
    navigate("/");
  };

  return (
    <div className="space-y-5">
      <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h1 className="text-xl font-bold text-[#12345B]">{t.myBenefits.title}</h1>
            <p className="text-xs text-[#63758A]">Signed in as {user.full_name}</p>
          </div>
          {statusMsg && (
            <span className="text-xs text-[#15966B] bg-[#E8F7F3] px-3 py-1.5 rounded-lg">
              {statusMsg}
            </span>
          )}
        </div>

        <div className="flex flex-wrap gap-2 border-b border-[#DFE8F2] pb-3">
          {(
            [
              ["saved", t.myBenefits.tabs.saved],
              ["applications", t.myBenefits.tabs.applications],
              ["checklists", t.myBenefits.tabs.checklists],
              ["history", t.myBenefits.tabs.history],
              ["privacy", t.myBenefits.tabs.privacy],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => switchTab(key)}
              className={`px-3.5 py-2 rounded-lg text-xs font-semibold transition-colors ${
                tab === key
                  ? "bg-[#12345B] text-white"
                  : "bg-[#F5F8FC] text-[#17324F] hover:bg-[#DCEEFF]/60"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Tab 1: Saved Schemes & Recommendations */}
      {tab === "saved" && (
        <div className="space-y-5">
          <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3">
            <h2 className="text-base font-bold text-[#12345B]">{t.myBenefits.tabs.saved}</h2>
            {!dashboard || dashboard.saved_schemes.length === 0 ? (
              <p className="text-xs text-[#63758A]">
                No saved schemes yet. Save schemes from the Discover page to track them here.
              </p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {dashboard.saved_schemes.map((item) => (
                  <SchemeCard key={item.scheme.id} scheme={item.scheme} />
                ))}
              </div>
            )}
          </div>

          {dashboard && dashboard.recommendations.length > 0 && (
            <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3">
              <h2 className="text-base font-bold text-[#12345B]">{t.home.recommendedTitle}</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {dashboard.recommendations.map((rec) => (
                  <SchemeCard
                    key={rec.scheme.id}
                    scheme={rec.scheme}
                    recommendationNote={language === "ta" ? rec.explanation_ta : rec.explanation_en}
                  />
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Application Tracker */}
      {tab === "applications" && (
        <div className="space-y-5">
          <div className="bg-[#FFF6E8] border border-[#D58A26]/40 rounded-xl px-4 py-3 text-xs text-[#17324F] flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-[#D58A26] shrink-0" />
            <span>{t.myBenefits.manualStatusNote}</span>
          </div>

          <form
            onSubmit={handleCreateApp}
            className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3"
          >
            <h2 className="text-sm font-bold text-[#12345B] flex items-center gap-1.5">
              <Plus className="w-4 h-4 text-[#1768A5]" />
              <span>{t.myBenefits.addApplication}</span>
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
              <select
                required
                aria-label="Select scheme to track"
                value={newAppSchemeId}
                onChange={(e) => setNewAppSchemeId(e.target.value)}
                className="px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
              >
                <option value="">Select verified scheme...</option>
                {allSchemes.map((s) => (
                  <option key={s.id} value={String(s.id)}>
                    {s.short_title}
                  </option>
                ))}
              </select>
              <input
                type="text"
                value={newAppRef}
                onChange={(e) => setNewAppRef(e.target.value)}
                placeholder="Application Reference (optional)"
                className="px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
              />
              <input
                type="text"
                value={newAppNext}
                onChange={(e) => setNewAppNext(e.target.value)}
                placeholder="Next action (e.g. Visit e-Sevai)"
                className="px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
              />
              <input
                type="text"
                value={newAppNotes}
                onChange={(e) => setNewAppNotes(e.target.value)}
                placeholder="Personal notes"
                className="px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
              />
            </div>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-[#12345B] text-white text-xs font-semibold"
            >
              Add Tracker Record
            </button>
          </form>

          <div className="space-y-3">
            {applications.length === 0 ? (
              <div className="bg-white border border-[#DFE8F2] rounded-2xl p-8 text-center text-xs text-[#63758A]">
                No manually tracked applications yet.
              </div>
            ) : (
              applications.map((app) => (
                <div
                  key={app.id}
                  className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3 text-xs"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div>
                      <Link
                        to={`/schemes/${app.scheme_slug}`}
                        className="text-base font-bold text-[#12345B] hover:text-[#1768A5]"
                      >
                        {app.scheme_title}
                      </Link>
                      <div className="text-[#63758A]">
                        {app.department_name} · Ref: {app.application_reference || "Not entered"} ·
                        Updated: {app.user_updated_date} (Manual)
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <select
                        aria-label={`Status for ${app.scheme_title}`}
                        value={app.status}
                        onChange={(e) => void handleUpdateStatus(app.id, e.target.value)}
                        className="px-2.5 py-1.5 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC] font-semibold"
                      >
                        {APP_STATUSES.map((st) => (
                          <option key={st} value={st}>
                            {st.replace(/_/g, " ")}
                          </option>
                        ))}
                      </select>
                      <button
                        type="button"
                        aria-label="Delete application record"
                        onClick={() => void api.del(`/citizen/applications/${app.id}`).then(loadData)}
                        className="p-1.5 text-[#CE4D4D] hover:bg-red-50 rounded-lg"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>

                  {app.next_action && (
                    <div className="text-[#17324F]">
                      <span className="font-semibold">Next Action:</span> {app.next_action}
                    </div>
                  )}
                  {app.notes && <div className="text-[#63758A]">{app.notes}</div>}

                  {/* Document Upload & Attachments */}
                  <div className="pt-2 border-t border-[#DFE8F2] space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <label className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC] hover:bg-[#DCEEFF]/50 cursor-pointer font-medium">
                        <FileUp className="w-3.5 h-3.5 text-[#1768A5]" />
                        <span>{t.myBenefits.uploadDoc}</span>
                        <input
                          type="file"
                          accept=".pdf,.docx,.txt,.png,.jpg,.jpeg"
                          className="hidden"
                          onChange={(e) => {
                            const f = e.target.files?.[0];
                            if (f) void handleUploadFile(app.id, f);
                          }}
                        />
                      </label>
                      {app.official_application_url && (
                        <a
                          href={app.official_application_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-[#1768A5] hover:underline"
                        >
                          <span>Official Portal</span>
                          <ExternalLink className="w-3 h-3" />
                        </a>
                      )}
                    </div>

                    {app.attachments.map((att) => (
                      <div
                        key={att.id}
                        className="bg-[#F5F8FC] rounded-xl p-3 flex items-start justify-between gap-3"
                      >
                        <div className="min-w-0">
                          <div className="font-semibold text-[#12345B]">{att.file_name}</div>
                          {att.extracted_text_preview && (
                            <p className="text-[11px] text-[#63758A] line-clamp-2 mt-0.5">
                              {att.extracted_text_preview}
                            </p>
                          )}
                        </div>
                        <button
                          type="button"
                          onClick={() => void handleDeleteAttachment(app.id, att.id)}
                          className="text-[11px] text-[#CE4D4D] hover:underline shrink-0"
                        >
                          Delete permanently
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Tab 3: Pending Document Checklists */}
      {tab === "checklists" && (
        <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3">
          <h2 className="text-base font-bold text-[#12345B]">Pending Document Checklists</h2>
          {!dashboard || dashboard.pending_documents.length === 0 ? (
            <p className="text-xs text-[#63758A]">
              No pending documents across your saved schemes.
            </p>
          ) : (
            <div className="space-y-2">
              {dashboard.pending_documents.map((d) => (
                <div
                  key={`${d.scheme_id}-${d.scheme_document_id}`}
                  className="border border-[#DFE8F2] rounded-xl p-3 flex items-center justify-between gap-3 text-xs"
                >
                  <div>
                    <div className="font-semibold text-[#12345B]">
                      {language === "ta" && d.document_name_ta ? d.document_name_ta : d.document_name_en}
                    </div>
                    <div className="text-[#63758A]">{d.scheme_title}</div>
                  </div>
                  <select
                    value={d.status}
                    onChange={(e) =>
                      void handleUpdateChecklist(d.scheme_id, d.scheme_document_id, e.target.value)
                    }
                    className="px-2.5 py-1.5 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
                  >
                    <option value="need_to_obtain">Need to obtain</option>
                    <option value="available">Available</option>
                    <option value="not_available">Not available</option>
                    <option value="not_applicable">Not applicable</option>
                  </select>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Assessments & Viewed Schemes */}
      {tab === "history" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3">
            <h2 className="text-base font-bold text-[#12345B]">Saved Eligibility Assessments</h2>
            {!dashboard || dashboard.assessments.length === 0 ? (
              <p className="text-xs text-[#63758A]">No saved assessments yet.</p>
            ) : (
              <div className="space-y-2 text-xs">
                {dashboard.assessments.map((a) => (
                  <div key={a.id} className="border border-[#DFE8F2] rounded-xl p-3">
                    <div className="font-semibold text-[#12345B]">
                      Assessment #{a.id} · {new Date(a.created_at).toLocaleDateString()}
                    </div>
                    <div className="text-[#63758A] mt-1">
                      Appears eligible: {a.summary.appears_eligible ?? 0} · More info:{" "}
                      {a.summary.more_info_required ?? 0}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3">
            <h2 className="text-base font-bold text-[#12345B]">Recently Viewed Schemes</h2>
            {!dashboard || dashboard.viewed_schemes.length === 0 ? (
              <p className="text-xs text-[#63758A]">No recently viewed schemes recorded.</p>
            ) : (
              <div className="space-y-2 text-xs">
                {dashboard.viewed_schemes.map((v) => (
                  <Link
                    key={v.scheme.id}
                    to={`/schemes/${v.scheme.slug}`}
                    className="block border border-[#DFE8F2] rounded-xl p-3 hover:bg-[#F5F8FC]"
                  >
                    <div className="font-semibold text-[#12345B]">{v.scheme.short_title}</div>
                    <div className="text-[#63758A]">{v.scheme.department_name_en}</div>
                  </Link>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 5: Profile & Privacy Controls */}
      {tab === "privacy" && (
        <div className="bg-white border border-[#DFE8F2] rounded-2xl p-6 space-y-5 max-w-2xl">
          <h2 className="text-base font-bold text-[#12345B]">{t.myBenefits.tabs.privacy}</h2>
          <form onSubmit={handleSaveProfile} className="space-y-3 text-xs">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block font-semibold text-[#12345B] mb-1">Occupation</label>
                <input
                  type="text"
                  value={occupation}
                  onChange={(e) => setOccupation(e.target.value)}
                  placeholder="e.g. student, farmer, entrepreneur"
                  className="w-full px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
                />
              </div>
              <div>
                <label className="block font-semibold text-[#12345B] mb-1">Age</label>
                <input
                  type="number"
                  min={0}
                  max={120}
                  value={age}
                  onChange={(e) => setAge(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
                />
              </div>
              <div>
                <label className="block font-semibold text-[#12345B] mb-1">District (Tamil Nadu)</label>
                <input
                  type="text"
                  value={district}
                  onChange={(e) => setDistrict(e.target.value)}
                  placeholder="e.g. Chennai, Tirunelveli, Madurai"
                  className="w-full px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
                />
              </div>
              <div>
                <label className="block font-semibold text-[#12345B] mb-1">Annual Income (₹)</label>
                <input
                  type="number"
                  min={0}
                  value={annualIncome}
                  onChange={(e) => setAnnualIncome(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
                />
              </div>
            </div>

            <div className="space-y-2 pt-2 border-t border-[#DFE8F2]">
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={consentProfile}
                  onChange={(e) => setConsentProfile(e.target.checked)}
                />
                <span>Allow saving my optional profile fields</span>
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={consentPers}
                  onChange={(e) => setConsentPers(e.target.checked)}
                />
                <span>Allow personalised scheme matching based on my profile and searches</span>
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={consentAssess}
                  onChange={(e) => setConsentAssess(e.target.checked)}
                />
                <span>Allow saving eligibility assessment history</span>
              </label>
            </div>

            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-[#12345B] text-white font-semibold"
            >
              Save Profile & Consent
            </button>
          </form>

          <div className="pt-4 border-t border-[#DFE8F2] flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => void handleExportData()}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg border border-[#DFE8F2] text-xs font-semibold text-[#12345B]"
            >
              <Download className="w-3.5 h-3.5" />
              <span>{t.myBenefits.exportData}</span>
            </button>
            <button
              type="button"
              onClick={() => void handleDeleteAccount()}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg border border-[#CE4D4D] text-xs font-semibold text-[#CE4D4D] hover:bg-red-50"
            >
              <Trash2 className="w-3.5 h-3.5" />
              <span>{t.myBenefits.deleteAccount}</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
