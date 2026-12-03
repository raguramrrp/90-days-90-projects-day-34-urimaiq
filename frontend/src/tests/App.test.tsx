import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AppProvider } from "../contexts/AppContext";
import { AppRoutes } from "../App";

const mockCategories = [
  {
    id: 1,
    slug: "housing",
    name_en: "Housing",
    name_ta: "வீட்டுவசதி",
    description_en: "Housing support",
    description_ta: "வீடு",
    icon_key: "home",
    display_order: 1,
    scheme_count: 1,
  },
  {
    id: 2,
    slug: "education",
    name_en: "Education",
    name_ta: "கல்வி",
    description_en: "Scholarships",
    description_ta: "கல்வி",
    icon_key: "graduation-cap",
    display_order: 2,
    scheme_count: 2,
  },
];

const mockSchemes = [
  {
    id: 1,
    scheme_code: "TN-GHEA-002",
    official_name: "Tamil Nadu Girls Higher Education Assurance Scheme",
    short_title: "TN Girls Higher Education Support",
    slug: "tn-girls-higher-education-support",
    description: "Monthly ₹1,000 scholarship for girl students in Tamil Nadu.",
    department_id: 1,
    department_name_en: "Social Welfare Department, Govt. of Tamil Nadu",
    department_name_ta: "சமூக நலத்துறை",
    category_id: 2,
    category_slug: "education",
    category_name_en: "Education",
    category_name_ta: "கல்வி",
    government_level: "state",
    state_applicability: "Tamil Nadu",
    district_applicability: null,
    beneficiary_groups: ["Girl students"],
    eligibility_summary: "Girl students from TN Govt schools enrolled in higher education.",
    benefits_summary: "₹1,000 per month",
    benefit_amount_text: "₹1,000 / month",
    official_information_url: "https://www.tn.gov.in/",
    official_application_url: "https://pudhumaipenn.tn.gov.in/",
    application_end_date: null,
    scheme_status: "active",
    last_verified_date: "2026-12-01",
    verification_status: "verified",
    is_published: true,
    has_calculator: true,
    tamil_translation: {
      id: 1,
      language_code: "ta",
      short_title: "தமிழ்நாடு மாணவிகள் உயர்கல்வி உதவித் திட்டம்",
      description: "மாணவிகளுக்கு மாதம் ₹1,000 உதவித்தொகை.",
      eligibility_summary: "அரசுப் பள்ளி மாணவிகள்.",
      benefits_summary: "மாதம் ₹1,000",
      application_process: "UMIS மூலம் விண்ணப்பிக்கவும்.",
      review_status: "verified",
      reviewed_at: null,
    },
    match_score: 0.95,
    match_reasons: ["Matches terms: student", "Verified official government source"],
  },
  {
    id: 2,
    scheme_code: "TN-RCHS-004",
    official_name: "Tamil Nadu Rural Concrete Housing Scheme",
    short_title: "TN Rural Concrete Housing",
    slug: "tn-rural-concrete-housing",
    description: "Rural RCC housing assistance in Tamil Nadu.",
    department_id: 2,
    department_name_en: "Rural Development Department, Govt. of Tamil Nadu",
    department_name_ta: "ஊரக வளர்ச்சித் துறை",
    category_id: 1,
    category_slug: "housing",
    category_name_en: "Housing",
    category_name_ta: "வீட்டுவசதி",
    government_level: "state",
    state_applicability: "Tamil Nadu",
    district_applicability: null,
    beneficiary_groups: ["Rural families"],
    eligibility_summary: "Rural households living in huts.",
    benefits_summary: "Stage-wise DBT housing grant",
    benefit_amount_text: "DBT housing support",
    official_information_url: "https://tnrd.tn.gov.in/",
    official_application_url: "https://tnrd.tn.gov.in/",
    application_end_date: null,
    scheme_status: "active",
    last_verified_date: "2026-12-01",
    verification_status: "verified",
    is_published: true,
    has_calculator: false,
    tamil_translation: null,
    match_score: 0.85,
    match_reasons: ["Verified official government source"],
  },
];

function setupFetchMock() {
  globalThis.fetch = vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    const jsonResp = (data: unknown) =>
      new Response(JSON.stringify(data), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });

    if (url.includes("/schemes/stats")) {
      return jsonResp({
        verified_schemes_count: 14,
        departments_count: 11,
        categories_count: 12,
        authenticated: false,
        matching_profile_count: null,
        saved_schemes_count: null,
        tracked_applications_count: null,
        latest_assessment_eligible_count: null,
      });
    }
    if (url.includes("/schemes/categories")) return jsonResp(mockCategories);
    if (url.includes("/schemes/departments")) return jsonResp([]);
    if (url.includes("/schemes/updates")) {
      return jsonResp([
        {
          id: 1,
          scheme_id: 1,
          scheme_title: "Pudhumai Penn Scheme",
          department_name: "Social Welfare Department",
          title_en: "Pudhumai Penn Verified Guidelines",
          title_ta: "புதுமைப் பெண் வழிகாட்டுதல்கள்",
          summary_en: "Official portal verified.",
          summary_ta: "சரிபார்க்கப்பட்டது.",
          source_url: "https://www.tn.gov.in/",
          published_date: "2025-04-01",
          verified_date: "2026-12-01",
          is_verified: true,
        },
      ]);
    }
    if (url.includes("/schemes/suggestions")) {
      return jsonResp({ suggestions: [], recent_history: [] });
    }
    if (url.includes("/schemes/compare")) {
      return jsonResp({
        schemes: mockSchemes,
        comparison_matrix: [
          {
            attribute: "Scheme Name",
            differs: true,
            values: ["TN Girls Higher Education Support", "TN Rural Concrete Housing"],
          },
        ],
        neutrality_note: "Neutral factual comparison.",
      });
    }
    if (url.includes("/schemes?")) {
      if (url.includes("q=emptytest")) {
        return jsonResp({ total: 0, page: 1, page_size: 9, total_pages: 0, items: [] });
      }
      return jsonResp({ total: 2, page: 1, page_size: 9, total_pages: 1, items: mockSchemes });
    }
    if (url.includes("/eligibility/questions")) {
      return jsonResp({
        questions: [
          {
            field: "state",
            type: "select",
            label_en: "State of Residence",
            label_ta: "வசிக்கும் மாநிலம்",
            options: [{ value: "Tamil Nadu", label_en: "Tamil Nadu", label_ta: "தமிழ்நாடு" }],
            help_en: "State help",
            help_ta: "உதவி",
          },
        ],
      });
    }
    if (url.includes("/eligibility/evaluate")) {
      return jsonResp({
        saved: false,
        disclaimer_en: "Informational only.",
        disclaimer_ta: "தகவலுக்கு மட்டுமே.",
        summary: { appears_eligible: 1, more_info_required: 0, appears_ineligible: 0 },
        results: [
          {
            scheme_id: 1,
            scheme_title: "Pudhumai Penn Scheme",
            scheme_title_ta: "புதுமைப் பெண் திட்டம்",
            scheme_slug: "pudhumai-penn-scheme",
            department_name: "Social Welfare",
            official_information_url: "https://www.tn.gov.in/",
            last_verified_date: "2026-12-01",
            outcome: "appears_eligible",
            outcome_label_en: "Appears eligible based on provided information",
            outcome_label_ta: "தகுதியுள்ளதாகத் தெரிகிறது",
            satisfied_conditions: [{ field: "state", description_en: "Tamil Nadu", description_ta: "தமிழ்நாடு" }],
            unsatisfied_conditions: [],
            missing_information: [],
            supporting_rules: [],
            verify_before_applying: ["Verify on official portal"],
            score: 1.0,
          },
        ],
      });
    }
    if (url.includes("/support/articles")) {
      return jsonResp([
        {
          id: 1,
          slug: "how-it-works",
          category: "eligibility",
          title_en: "How Eligibility Works",
          title_ta: "தகுதி சரிபார்ப்பு",
          body_en: "Informational rule matching.",
          body_ta: "தகவல் வழிகாட்டுதல்.",
          is_faq: true,
        },
      ]);
    }
    return jsonResp({});
  });
}

function renderAt(route: string) {
  return render(
    <AppProvider>
      <MemoryRouter initialEntries={[route]}>
        <AppRoutes />
      </MemoryRouter>
    </AppProvider>
  );
}

describe("URIMAIQ Frontend Workflows", () => {
  beforeEach(() => {
    localStorage.clear();
    setupFetchMock();
  });

  it("renders horizontal top navigation, hero banner, real stats, categories, and toggles Tamil language", async () => {
    const user = userEvent.setup();
    renderAt("/");

    expect(
      await screen.findByText("Find the Government Support You May Be Eligible For")
    ).toBeInTheDocument();
    expect(screen.getByText("14")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Discover" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Eligibility" })).toBeInTheDocument();

    const langBtn = screen.getByRole("button", { name: /Toggle language/i });
    await user.click(langBtn);

    expect(
      await screen.findByText("உங்களுக்குத் தகுதியான அரசு நலத்திட்டங்களைக் கண்டறியுங்கள்")
    ).toBeInTheDocument();
  });

  it("supports scheme discovery and empty-state clear filters", async () => {
    const user = userEvent.setup();
    renderAt("/discover?q=emptytest");

    expect(
      await screen.findByText("No matching verified schemes were found for these filters.")
    ).toBeInTheDocument();
    const clearBtns = screen.getAllByRole("button", { name: /Clear Filters/i });
    await user.click(clearBtns[clearBtns.length - 1]);

    expect(await screen.findByText("TN Girls Higher Education Support")).toBeInTheDocument();
  });

  it("runs dynamic eligibility workflow and displays informational outcome", async () => {
    const user = userEvent.setup();
    renderAt("/eligibility");

    const evalBtn = await screen.findByRole("button", { name: /Evaluate Eligibility/i });
    await user.click(evalBtn);

    expect(
      await screen.findByText("Appears eligible based on provided information")
    ).toBeInTheDocument();
  });

  it("compares two schemes side-by-side", async () => {
    localStorage.setItem("urimaiq_compare_ids", JSON.stringify([1, 2]));
    renderAt("/compare");

    await waitFor(() => {
      expect(screen.getByText("Scheme Name")).toBeInTheDocument();
    });
    expect(screen.getAllByText("TN Rural Concrete Housing").length).toBeGreaterThanOrEqual(2);
  });

  it("blocks unauthenticated users from admin route and renders support center", async () => {
    renderAt("/admin");
    expect(
      await screen.findByText("Find the Government Support You May Be Eligible For")
    ).toBeInTheDocument();

    renderAt("/support");
    expect(await screen.findByText("How Eligibility Works")).toBeInTheDocument();
  });
});
