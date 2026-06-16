// TypeScript types for the AI Resume Screener

export type UserRole = 'candidate' | 'recruiter' | 'admin';
export type JobStatus = 'draft' | 'active' | 'paused' | 'closed';
export type ApplicationStatus =
  | 'applied'
  | 'reviewing'
  | 'shortlisted'
  | 'interview'
  | 'offered'
  | 'rejected'
  | 'withdrawn';

// ─── User Types ───────────────────────────────────────────────────────────────
export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  is_verified: boolean;
  phone?: string;
  location?: string;
  linkedin_url?: string;
  avatar_url?: string;
  created_at: string;
  updated_at: string;
}

export interface UserCreate {
  email: string;
  password: string;
  full_name: string;
  role: 'candidate' | 'recruiter';
}

export interface UserUpdate {
  full_name?: string;
  phone?: string;
  location?: string;
  linkedin_url?: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

// ─── Resume Types ─────────────────────────────────────────────────────────────
export interface Resume {
  id: string;
  user_id: string;
  file_name: string;
  file_size: number;
  file_type: string;
  is_primary: boolean;
  is_parsed: boolean;
  ats_score?: number;
  parse_error?: string;
  created_at: string;
  updated_at: string;
}

export interface Skills {
  technical: string[];
  soft: string[];
  tools: string[];
}

export interface ExperienceEntry {
  title: string;
  company: string;
  duration: string;
  years: number;
  description: string;
}

export interface EducationEntry {
  degree: string;
  institution: string;
  year?: number;
  gpa?: number;
  field_of_study?: string;
}

export interface CertificationEntry {
  name: string;
  issuer: string;
  year?: number;
}

export interface ProjectEntry {
  name: string;
  description: string;
  tech_stack: string[];
}

export interface ParsedResumeData {
  id: string;
  resume_id: string;
  candidate_name?: string;
  email?: string;
  phone?: string;
  location?: string;
  linkedin_url?: string;
  github_url?: string;
  summary?: string;
  skills?: Skills;
  experience?: ExperienceEntry[];
  education?: EducationEntry[];
  certifications?: CertificationEntry[];
  projects?: ProjectEntry[];
  languages?: Array<{ language: string; proficiency: string }>;
  total_experience_years?: number;
  highest_education_level?: string;
  ats_score?: number;
  ats_suggestions?: string[];
  completeness_score?: number;
  keyword_density?: number;
  readability_score?: number;
  ai_summary?: string;
}

export interface ResumeDetail extends Resume {
  parsed_data?: ParsedResumeData;
}

export interface ATSScoreResponse {
  ats_score: number;
  suggestions: string[];
  completeness_score: number;
  keyword_density: number;
  readability_score: number;
  sections_found: string[];
  sections_missing: string[];
  keyword_matches: string[];
}

// ─── Job Types ────────────────────────────────────────────────────────────────
export interface Job {
  id: string;
  recruiter_id: string;
  title: string;
  description: string;
  company: string;
  location?: string;
  employment_type?: string;
  experience_level?: string;
  min_experience_years?: number;
  max_experience_years?: number;
  salary_min?: number;
  salary_max?: number;
  salary_currency: string;
  is_remote: boolean;
  status: JobStatus;
  deadline?: string;
  required_skills?: string[];
  preferred_skills?: string[];
  required_education?: string;
  application_count: number;
  created_at: string;
  updated_at: string;
}

export interface JobCreate {
  title: string;
  description: string;
  company: string;
  location?: string;
  employment_type?: string;
  experience_level?: string;
  min_experience_years?: number;
  max_experience_years?: number;
  salary_min?: number;
  salary_max?: number;
  is_remote?: boolean;
  deadline?: string;
  required_skills?: string[];
  preferred_skills?: string[];
}

export type JobUpdate = Partial<JobCreate>;

// ─── Application Types ────────────────────────────────────────────────────────
export interface Ranking {
  overall_score: number;
  semantic_score: number;
  skill_score: number;
  experience_score: number;
  education_score: number;
  skill_matches: string[];
  missing_skills: string[];
  ai_summary?: string;
  rank_position?: number;
  is_shortlisted: boolean;
}

export interface Application {
  id: string;
  job_id: string;
  candidate_id: string;
  resume_id?: string;
  status: ApplicationStatus;
  cover_letter?: string;
  created_at: string;
  updated_at: string;
  // Nested
  job?: Job;
  candidate?: User;
  ranking?: Ranking;
}

export interface ApplicationCreate {
  job_id: string;
  resume_id?: string;
  cover_letter?: string;
}

export interface RecruiterNote {
  id: string;
  application_id: string;
  recruiter_id: string;
  content: string;
  is_private: boolean;
  created_at: string;
}

// ─── Notification Types ───────────────────────────────────────────────────────
export interface Notification {
  id: string;
  title: string;
  message: string;
  notification_type: string;
  is_read: boolean;
  action_url?: string;
  created_at: string;
}

// ─── Analytics Types ──────────────────────────────────────────────────────────
export interface RecruiterDashboard {
  total_applications: number;
  total_jobs: number;
  applications_by_status: Record<string, number>;
  applications_by_job: Array<{ job_title: string; count: number }>;
  recent_applications: Application[];
  top_skills: Array<{ skill: string; count: number }>;
  score_distribution: Array<{ range: string; count: number }>;
  hiring_funnel: Record<string, number>;
}

export interface CandidateDashboard {
  total_applications: number;
  by_status: Record<string, number>;
  avg_match_score?: number;
  recent_applications: Application[];
}

// ─── Pagination ───────────────────────────────────────────────────────────────
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

// ─── API Error ────────────────────────────────────────────────────────────────
export interface ApiError {
  error: string;
  message?: string;
  detail?: string | Array<{ field: string; message: string }>;
}
