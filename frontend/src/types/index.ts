export type Language = "en" | "ta";

export interface UserProfile {
  age: number | null;
  state: string;
  district: string | null;
  occupation: string | null;
  education_level: string | null;
  annual_income: number | null;
  employment_status: string | null;
  gender: string | null;
  is_farmer: boolean | null;
  has_disability: boolean | null;
  disability_percentage: number | null;
  residence_type: string | null;
  family_size: number | null;
  interests: string[];
  consent_save_profile: boolean;
  consent_personalization: boolean;
  consent_save_assessments: boolean;
  notification_preferences: Record<string, boolean>;
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  preferred_language: Language;
  roles: string[];
  permissions: string[];
  profile: UserProfile | null;
  created_at: string;
}

export interface Category {
  id: number;
  slug: string;
  name_en: string;
  name_ta: string;
  description_en: string;
  description_ta: string;
  icon_key: string;
  display_order: number;
  scheme_count: number;
}

export interface Department {
  id: number;
  code: string;
  name_en: string;
  name_ta: string;
  government_level: string;
  state: string;
  official_website: string | null;
}

export interface SchemeTranslation {
  id: number;
  language_code: string;
  short_title: string;
  description: string;
  eligibility_summary: string;
  benefits_summary: string;
  application_process: string;
  review_status: string;
  reviewed_at: string | null;
}

export interface SchemeSummary {
  id: number;
  scheme_code: string;
  official_name: string;
  short_title: string;
  slug: string;
  description: string;
  department_id: number;
  department_name_en: string;
  department_name_ta: string;
  category_id: number;
  category_slug: string;
  category_name_en: string;
  category_name_ta: string;
  government_level: string;
  state_applicability: string;
  district_applicability: string | null;
  beneficiary_groups: string[];
  eligibility_summary: string;
  benefits_summary: string;
  benefit_amount_text: string | null;
  official_information_url: string;
  official_application_url: string | null;
  application_end_date: string | null;
  scheme_status: string;
  last_verified_date: string | null;
  verification_status: string;
  is_published: boolean;
  has_calculator: boolean;
  tamil_translation: SchemeTranslation | null;
  match_score: number | null;
  match_reasons: string[];
}

export interface SchemeDocumentItem {
  id: number;
  document_name_en: string;
  document_name_ta: string;
  why_needed_en: string;
  why_needed_ta: string;
  is_required: boolean;
  accepted_formats: string | null;
  instructions_en: string;
  instructions_ta: string;
}

export interface SchemeSourceItem {
  id: number;
  source_url: string;
  source_organisation: string;
  source_type: string;
  last_checked_date: string | null;
  last_verified_date: string | null;
  verification_status: string;
  link_status: string;
  review_notes: string;
  is_primary: boolean;
}

export interface SchemeRuleItem {
  id: number;
  rule_key: string;
  field_name: string;
  operator: string;
  expected_value: Record<string, unknown>;
  description_en: string;
  description_ta: string;
  official_rule_reference: string;
  is_mandatory: boolean;
  is_verified: boolean;
}

export interface SchemeUpdateItem {
  id: number;
  scheme_id: number;
  scheme_title: string;
  department_name: string;
  title_en: string;
  title_ta: string;
  summary_en: string;
  summary_ta: string;
  source_url: string;
  published_date: string;
  verified_date: string | null;
  is_verified: boolean;
}

export interface SchemeDetail extends SchemeSummary {
  age_requirements: string | null;
  income_requirements: string | null;
  occupation_requirements: string | null;
  education_requirements: string | null;
  other_conditions: string | null;
  application_process: string;
  application_start_date: string | null;
  source_publication_date: string | null;
  current_version: number;
  benefit_calc_config: Record<string, unknown> | null;
  sources: SchemeSourceItem[];
  eligibility_rules: SchemeRuleItem[];
  documents: SchemeDocumentItem[];
  faqs: {
    id: number;
    question_en: string;
    question_ta: string;
    answer_en: string;
    answer_ta: string;
  }[];
  updates: SchemeUpdateItem[];
  related_schemes: SchemeSummary[];
  disclaimer: string;
}

export interface EligibilityQuestion {
  field: string;
  type: "select" | "number" | "boolean";
  label_en: string;
  label_ta: string;
  options?: { value: string; label_en: string; label_ta: string }[];
  min?: number;
  max?: number;
  depends_on?: { field: string; value: unknown };
  help_en: string;
  help_ta: string;
}

export interface EligibilityResult {
  scheme_id: number;
  scheme_title: string;
  scheme_title_ta: string;
  scheme_slug: string;
  department_name: string;
  official_information_url: string;
  last_verified_date: string | null;
  outcome: "appears_eligible" | "appears_ineligible" | "more_info_required" | "cannot_assess";
  outcome_label_en: string;
  outcome_label_ta: string;
  satisfied_conditions: { field: string; description_en: string; description_ta: string }[];
  unsatisfied_conditions: { field: string; description_en: string; description_ta: string }[];
  missing_information: { field: string; description_en: string; description_ta: string }[];
  supporting_rules: { rule_key: string; reference: string; description_en: string; description_ta: string }[];
  verify_before_applying: string[];
  score: number;
}

export interface ApplicationRecord {
  id: number;
  scheme_id: number;
  scheme_title: string;
  scheme_slug: string;
  official_application_url: string | null;
  application_reference: string | null;
  submission_date: string | null;
  department_name: string;
  status: string;
  is_manual_status: boolean;
  status_source_note: string;
  documents_submitted: string[];
  notes: string;
  next_action: string;
  user_updated_date: string;
  attachments: {
    id: number;
    file_name: string;
    mime_type: string;
    file_size_bytes: number;
    extracted_text_preview: string;
    created_at: string;
  }[];
}
