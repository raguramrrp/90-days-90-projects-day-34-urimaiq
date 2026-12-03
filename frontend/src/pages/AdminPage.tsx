import React, { useCallback, useEffect, useRef, useState } from "react";
import { Navigate } from "react-router-dom";
import Plotly from "plotly.js-dist-min";
import { CheckCircle2, FileUp, Link2, Plus, ShieldAlert } from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../contexts/AppContext";
import { Category, Department, SchemeSummary } from "../types";

interface AnalyticsData {
  verified_scheme_count: number;
  unverified_scheme_count: number;
  expired_scheme_count: number;
  source_review_backlog: number;
  search_volume: number;
  popular_search_categories: { category: string; count: number }[];
  total_assessments: number;
  completed_assessments: number;
  assessment_completion_rate: number | null;
  saved_scheme_count: number;
  application_tracker_count: number;
  open_information_reports: number;
  schemes_by_category: { name: string; count: number }[];
  schemes_by_department: { name: string; count: number }[];
  schemes_by_government_level: { level: string; count: number }[];
}

export const AdminPage: React.FC = () => {
  const { user, authLoading } = useApp();
  const [tab, setTab] = useState<"schemes" | "import" | "reports" | "analytics" | "users" | "audit">(
    "schemes"
  );

  const [schemes, setSchemes] = useState<(SchemeSummary & { current_version?: number })[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [reports, setReports] = useState<
    {
      id: number;
      scheme_id: number | null;
      report_type: string;
      description: string;
      status: string;
      resolution_notes: string;
    }[]
  >([]);
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(null);
  const [users, setUsers] = useState<
    { id: number; email: string; full_name: string; roles: string[]; is_active: boolean }[]
  >([]);
  const [auditLogs, setAuditLogs] = useState<
    { id: number; actor_email: string; action: string; entity_type: string; created_at: string }[]
  >([]);
  const [feedback, setFeedback] = useState<string | null>(null);

  // Create scheme form
  const [newCode, setNewCode] = useState("");
  const [newTitle, setNewTitle] = useState("");
  const [newOfficialName, setNewOfficialName] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [newDeptId, setNewDeptId] = useState("");
  const [newCatId, setNewCatId] = useState("");
  const [newSourceUrl, setNewSourceUrl] = useState("https://www.tn.gov.in/");
  const [newSourceOrg, setNewSourceOrg] = useState("Government of Tamil Nadu");

  const catChartRef = useRef<HTMLDivElement>(null);
  const lvlChartRef = useRef<HTMLDivElement>(null);

  const isAllowed = Boolean(user?.roles.some((r) => r === "admin" || r === "reviewer"));
  const isAdmin = Boolean(user?.roles.includes("admin"));

  const loadAll = useCallback(async () => {
    if (!isAllowed) return;
    const [sch, cats, depts, reps, anl, logs] = await Promise.all([
      api.get<typeof schemes>("/admin/schemes"),
      api.get<Category[]>("/schemes/categories"),
      api.get<Department[]>("/schemes/departments"),
      api.get<typeof reports>("/admin/reports"),
      api.get<AnalyticsData>("/admin/analytics"),
      api.get<typeof auditLogs>("/admin/audit-logs?limit=40"),
    ]);
    setSchemes(sch);
    setCategories(cats);
    setDepartments(depts);
    setReports(reps);
    setAnalytics(anl);
    setAuditLogs(logs);
    if (depts.length > 0 && !newDeptId) setNewDeptId(String(depts[0].id));
    if (cats.length > 0 && !newCatId) setNewCatId(String(cats[0].id));
    if (isAdmin) {
      const u = await api.get<typeof users>("/admin/users");
      setUsers(u);
    }
  }, [isAdmin, isAllowed, newCatId, newDeptId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (tab !== "analytics" || !analytics) return;
    if (catChartRef.current) {
      try {
        void Plotly.newPlot(
          catChartRef.current,
          [
            {
              x: analytics.schemes_by_category.map((c) => c.name),
              y: analytics.schemes_by_category.map((c) => c.count),
              type: "bar",
              marker: { color: "#1768A5" },
            },
          ],
          {
            title: { text: "Schemes by Category (Database Records)", font: { size: 13 } },
            autosize: true,
            margin: { t: 36, l: 40, r: 16, b: 95 },
            height: 300,
          },
          { responsive: true, displayModeBar: false }
        );
      } catch {
        // jsdom fallback
      }
    }
    if (lvlChartRef.current) {
      try {
        void Plotly.newPlot(
          lvlChartRef.current,
          [
            {
              labels: analytics.schemes_by_government_level.map((l) => l.level.toUpperCase()),
              values: analytics.schemes_by_government_level.map((l) => l.count),
              type: "pie",
              marker: { colors: ["#12345B", "#159C8A", "#1768A5"] },
            },
          ],
          {
            title: { text: "Schemes by Government Level", font: { size: 13 } },
            margin: { t: 36, l: 16, r: 16, b: 16 },
            height: 300,
          },
          { responsive: true, displayModeBar: false }
        );
      } catch {
        // jsdom fallback
      }
    }
  }, [analytics, tab]);

  if (authLoading) return <div className="p-8 text-center text-sm">Loading...</div>;
  if (!user || !isAllowed) return <Navigate to="/" replace />;

  const handleCreateScheme = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/admin/schemes", {
        scheme_code: newCode,
        official_name: newOfficialName,
        short_title: newTitle,
        description: newDesc,
        department_id: Number(newDeptId),
        category_id: Number(newCatId),
        government_level: "state",
        state_applicability: "Tamil Nadu",
        official_information_url: newSourceUrl,
        source_organisation: newSourceOrg,
      });
      setNewCode("");
      setNewTitle("");
      setNewOfficialName("");
      setNewDesc("");
      setFeedback("Draft scheme created in review queue (not published until verified).");
      await loadAll();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Could not create scheme.");
    }
  };

  const handleVerify = async (schemeId: number) => {
    await api.post(`/admin/schemes/${schemeId}/verify`, {
      verification_status: "verified",
      publish: true,
      review_notes: "Verified by authorized reviewer via Admin Console.",
    });
    setFeedback("Scheme verified and published.");
    await loadAll();
  };

  const handleSourceCheck = async (schemeId: number) => {
    const res = await api.post<{
      valid_url: boolean;
      is_official_domain: boolean;
      expired: boolean;
    }>(`/admin/schemes/${schemeId}/check-source`);
    setFeedback(
      `Source check: valid=${res.valid_url}, official_domain=${res.is_official_domain}, expired=${res.expired}`
    );
    await loadAll();
  };

  const handleFileImport = async (endpoint: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    const res = await api.post<{ imported_count: number; duplicates_skipped: string[] }>(
      endpoint,
      fd
    );
    setFeedback(
      `Imported ${res.imported_count} pending-review item(s). Duplicates skipped: ${res.duplicates_skipped.length}.`
    );
    await loadAll();
  };

  return (
    <div className="space-y-5">
      <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h1 className="text-xl font-bold text-[#12345B]">URIMAIQ Governance & Admin Console</h1>
            <p className="text-xs text-[#63758A]">
              Manage schemes, verify official sources, review citizen reports, and monitor real
              database metrics.
            </p>
          </div>
          {feedback && (
            <span className="text-xs bg-[#E8F7F3] text-[#15966B] px-3 py-1.5 rounded-lg">
              {feedback}
            </span>
          )}
        </div>

        <div className="flex flex-wrap gap-2 border-b border-[#DFE8F2] pb-3 text-xs font-semibold">
          {(
            [
              ["schemes", "Schemes & Verification"],
              ["import", "Import Drafts (JSON/CSV/PDF)"],
              ["reports", `Citizen Reports (${reports.filter((r) => r.status === "pending").length})`],
              ["analytics", "Platform Analytics"],
              ...(isAdmin ? ([["users", "Users & Roles"]] as const) : []),
              ["audit", "Audit History"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setTab(key as typeof tab)}
              className={`px-3.5 py-2 rounded-lg ${
                tab === key ? "bg-[#12345B] text-white" : "bg-[#F5F8FC] text-[#17324F]"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Tab: Schemes */}
      {tab === "schemes" && (
        <div className="space-y-5">
          <form
            onSubmit={handleCreateScheme}
            className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3 text-xs"
          >
            <h2 className="text-sm font-bold text-[#12345B] flex items-center gap-1.5">
              <Plus className="w-4 h-4 text-[#1768A5]" />
              <span>Add Scheme to Review Queue</span>
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              <input
                required
                value={newCode}
                onChange={(e) => setNewCode(e.target.value)}
                placeholder="Unique Scheme Code (e.g. TN-NEW-015)"
                className="px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
              />
              <input
                required
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                placeholder="Short Title"
                className="px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
              />
              <input
                required
                value={newOfficialName}
                onChange={(e) => setNewOfficialName(e.target.value)}
                placeholder="Official Scheme Name"
                className="px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
              />
              <select
                value={newCatId}
                onChange={(e) => setNewCatId(e.target.value)}
                className="px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
              >
                {categories.map((c) => (
                  <option key={c.id} value={String(c.id)}>
                    {c.name_en}
                  </option>
                ))}
              </select>
              <select
                value={newDeptId}
                onChange={(e) => setNewDeptId(e.target.value)}
                className="px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
              >
                {departments.map((d) => (
                  <option key={d.id} value={String(d.id)}>
                    {d.name_en}
                  </option>
                ))}
              </select>
              <input
                required
                type="url"
                value={newSourceUrl}
                onChange={(e) => setNewSourceUrl(e.target.value)}
                placeholder="Official Source URL"
                className="px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
              />
              <input
                required
                value={newSourceOrg}
                onChange={(e) => setNewSourceOrg(e.target.value)}
                placeholder="Source Organisation"
                className="px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
              />
              <input
                required
                minLength={10}
                value={newDesc}
                onChange={(e) => setNewDesc(e.target.value)}
                placeholder="Verified Scheme Description"
                className="px-3 py-2 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]"
              />
            </div>
            <button type="submit" className="px-4 py-2 rounded-lg bg-[#12345B] text-white font-semibold">
              Create Unverified Draft
            </button>
          </form>

          <div className="bg-white border border-[#DFE8F2] rounded-2xl overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#F5F8FC] border-b border-[#DFE8F2] text-[#12345B]">
                <tr>
                  <th className="p-3">Code</th>
                  <th className="p-3">Scheme Title</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Published</th>
                  <th className="p-3">Verified Date</th>
                  <th className="p-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#DFE8F2]">
                {schemes.map((s) => (
                  <tr key={s.id}>
                    <td className="p-3 font-mono">{s.scheme_code}</td>
                    <td className="p-3 font-semibold text-[#12345B]">{s.short_title}</td>
                    <td className="p-3">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[11px] font-semibold ${
                          s.verification_status === "verified"
                            ? "bg-[#E8F7F3] text-[#15966B]"
                            : "bg-[#FFF6E8] text-[#D58A26]"
                        }`}
                      >
                        {s.verification_status}
                      </span>
                    </td>
                    <td className="p-3">{s.is_published ? "Yes" : "No (Isolated)"}</td>
                    <td className="p-3">{s.last_verified_date || "—"}</td>
                    <td className="p-3 flex items-center gap-2">
                      {s.verification_status !== "verified" && (
                        <button
                          type="button"
                          onClick={() => void handleVerify(s.id)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-[#15966B] text-white font-semibold"
                        >
                          <CheckCircle2 className="w-3 h-3" />
                          <span>Verify & Publish</span>
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => void handleSourceCheck(s.id)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-[#DFE8F2] text-[#1768A5]"
                      >
                        <Link2 className="w-3 h-3" />
                        <span>Check Source</span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Imports */}
      {tab === "import" && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          {[
            { title: "Import JSON Schemes", endpoint: "/admin/import/json", accept: ".json" },
            { title: "Import CSV Schemes", endpoint: "/admin/import/csv", accept: ".csv" },
            { title: "Import Official PDF Document", endpoint: "/admin/import/pdf", accept: ".pdf" },
          ].map((imp) => (
            <div key={imp.endpoint} className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3">
              <h3 className="text-sm font-bold text-[#12345B]">{imp.title}</h3>
              <p className="text-[#63758A]">
                All imported records enter the pending-review queue and never overwrite verified
                schemes automatically.
              </p>
              <label className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#12345B] text-white font-semibold cursor-pointer">
                <FileUp className="w-3.5 h-3.5" />
                <span>Select {imp.accept.toUpperCase()} File</span>
                <input
                  type="file"
                  accept={imp.accept}
                  className="hidden"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) void handleFileImport(imp.endpoint, f);
                  }}
                />
              </label>
            </div>
          ))}
        </div>
      )}

      {/* Tab: Citizen Reports */}
      {tab === "reports" && (
        <div className="bg-white border border-[#DFE8F2] rounded-2xl p-5 space-y-3 text-xs">
          <h2 className="text-sm font-bold text-[#12345B] flex items-center gap-1.5">
            <ShieldAlert className="w-4 h-4 text-[#D58A26]" />
            <span>Citizen Information Reports</span>
          </h2>
          {reports.length === 0 ? (
            <p className="text-[#63758A]">No information reports submitted.</p>
          ) : (
            reports.map((r) => (
              <div
                key={r.id}
                className="border border-[#DFE8F2] rounded-xl p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
              >
                <div>
                  <div className="font-semibold text-[#12345B]">
                    [{r.report_type}] Status: {r.status}
                  </div>
                  <p className="text-[#17324F] mt-0.5">{r.description}</p>
                </div>
                {r.status === "pending" && (
                  <button
                    type="button"
                    onClick={() =>
                      void api
                        .patch(`/admin/reports/${r.id}`, {
                          status: "resolved",
                          resolution_notes: "Reviewed and addressed by administrator.",
                        })
                        .then(loadAll)
                    }
                    className="px-3 py-1.5 rounded-lg bg-[#15966B] text-white font-semibold shrink-0"
                  >
                    Mark Resolved
                  </button>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {/* Tab: Real Analytics */}
      {tab === "analytics" && analytics && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 text-xs">
            {[
              ["Verified Schemes", analytics.verified_scheme_count],
              ["Unverified / Draft", analytics.unverified_scheme_count],
              ["Review Backlog", analytics.source_review_backlog],
              ["Search Volume", analytics.search_volume],
              ["Saved Schemes", analytics.saved_scheme_count],
              ["Open Reports", analytics.open_information_reports],
            ].map(([label, val]) => (
              <div key={String(label)} className="bg-white border border-[#DFE8F2] rounded-xl p-4">
                <div className="text-[#63758A]">{label}</div>
                <div className="text-xl font-bold text-[#12345B] mt-1">{val}</div>
              </div>
            ))}
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div ref={catChartRef} className="bg-white border border-[#DFE8F2] rounded-2xl p-4 min-h-[320px] overflow-hidden" />
            <div ref={lvlChartRef} className="bg-white border border-[#DFE8F2] rounded-2xl p-4 min-h-[320px] overflow-hidden" />
          </div>
        </div>
      )}

      {/* Tab: Users (Admin only) */}
      {tab === "users" && isAdmin && (
        <div className="bg-white border border-[#DFE8F2] rounded-2xl overflow-x-auto text-xs">
          <table className="w-full text-left">
            <thead className="bg-[#F5F8FC] border-b border-[#DFE8F2]">
              <tr>
                <th className="p-3">Name</th>
                <th className="p-3">Email</th>
                <th className="p-3">Current Roles</th>
                <th className="p-3">Assign Role</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#DFE8F2]">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="p-3 font-semibold">{u.full_name}</td>
                  <td className="p-3">{u.email}</td>
                  <td className="p-3">{u.roles.join(", ")}</td>
                  <td className="p-3">
                    <select
                      value={u.roles[0] || "citizen"}
                      onChange={(e) =>
                        void api
                          .patch(`/admin/users/${u.id}/role?role_name=${e.target.value}`)
                          .then(loadAll)
                      }
                      className="px-2 py-1 rounded border border-[#DFE8F2] bg-[#F5F8FC]"
                    >
                      <option value="citizen">citizen</option>
                      <option value="reviewer">reviewer</option>
                      <option value="admin">admin</option>
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab: Audit Logs */}
      {tab === "audit" && (
        <div className="bg-white border border-[#DFE8F2] rounded-2xl overflow-x-auto text-xs">
          <table className="w-full text-left">
            <thead className="bg-[#F5F8FC] border-b border-[#DFE8F2]">
              <tr>
                <th className="p-3">Timestamp</th>
                <th className="p-3">Actor</th>
                <th className="p-3">Action</th>
                <th className="p-3">Entity</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#DFE8F2]">
              {auditLogs.map((log) => (
                <tr key={log.id}>
                  <td className="p-3 text-[#63758A]">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                  <td className="p-3">{log.actor_email}</td>
                  <td className="p-3 font-semibold text-[#12345B]">{log.action}</td>
                  <td className="p-3">{log.entity_type}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
