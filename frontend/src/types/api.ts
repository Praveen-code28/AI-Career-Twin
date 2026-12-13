/**
 * API Type Definitions
 * Based on the backend FastAPI /api/v1 contracts
 */

// ============================================
// Base Types
// ============================================

export interface ResponseMeta {
  request_id: string;
  session_id: string;
  model?: string;
  duration_ms?: number;
  warnings?: string[];
  generated_at?: string;
}

export interface ErrorResponse {
  error: {
    code: string;
    message: string;
    details?: Record<string, unknown>;
  };
}

// ============================================
// Authentication Types
// ============================================

export interface RegisterRequest {
  email: string;
  password: string;
  full_name?: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface UserOut {
  id: string;
  email: string;
  full_name?: string;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: UserOut;
}

// ============================================
// Profile Types
// ============================================

export interface ProfileUpdate {
  headline?: string;
  location?: string;
  target_role?: string;
  years_experience?: number;
  preferences?: Record<string, unknown>;
}

export interface ProfileOut {
  user_id: string;
  headline?: string;
  location?: string;
  target_role?: string;
  years_experience?: number;
  preferences: Record<string, unknown>;
  default_session_id?: string;
}

export interface MemoryEntry {
  id: string;
  kind: string;
  agent: string;
  content: string;
  importance: number;
  created_at: string;
}

export interface MemoryListResponse {
  count: number;
  items: MemoryEntry[];
}

// ============================================
// Resume Types
// ============================================

export interface UploadResumeMeta {
  filename?: string;
  content_type?: string;
  size_bytes: number;
}

export interface ResumeAnalysis {
  resume: ResumeProfile;
  ats: ATSAnalysis;
  skills: SkillsAnalysis;
  warnings: string[];
}

export interface ResumeProfile {
  candidate_name?: string;
  headline?: string;
  contact?: ContactInfo;
  experience: ExperienceItem[];
  education: EducationItem[];
  projects: ProjectItem[];
  skills: SkillItem[];
  resume_id: string;
}

export interface ContactInfo {
  email?: string;
  phone?: string;
  linkedin?: string;
  github?: string;
  website?: string;
  location?: string;
}

export interface ExperienceItem {
  company: string;
  title: string;
  start_date: string;
  end_date?: string;
  description: string;
  technologies: string[];
  achievements: string[];
}

export interface EducationItem {
  institution: string;
  degree: string;
  field_of_study?: string;
  start_date?: string;
  end_date?: string;
  gpa?: string;
}

export interface ProjectItem {
  name: string;
  description: string;
  technologies: string[];
  url?: string;
  role?: string;
}

export interface SkillItem {
  name: string;
  category?: string;
  proficiency?: string;
  evidence?: string[];
}

export interface ATSAnalysis {
  overall: number;
  keyword_coverage: number;
  subscores: Record<string, number>;
  missing_keywords: string[];
  recommendations: string[];
}

export interface SkillsAnalysis {
  groups: SkillGroup[];
  total: number;
}

export interface SkillGroup {
  category: string;
  skills: SkillItem[];
}

export interface UploadResumeResponse {
  session_id: string;
  resume_id: string;
  analysis: ResumeAnalysis;
  upload: UploadResumeMeta;
  meta: ResponseMeta;
}

export interface AnalyzeResumeRequest {
  session_id?: string;
  resume_id?: string;
  text?: string;
  job_description?: string;
  target_role?: string;
  allow_cloud?: boolean;
}

export interface ATSAgentReport {
  overall: number;
  keyword_alignment: number;
  experience_alignment: number;
  matched_skills: string[];
  missing_skills: string[];
  keyword_breakdown: KeywordBreakdown[];
  recommendations: string[];
  warnings: string[];
  model?: string;
  deterministic: boolean;
}

export interface KeywordBreakdown {
  keyword: string;
  in_resume: boolean;
  in_job_description: boolean;
  frequency_resume?: number;
  frequency_jd?: number;
}

export interface AnalyzeResumeResponse {
  session_id: string;
  resume_id?: string;
  report: ATSAgentReport;
  meta: ResponseMeta;
}

// ============================================
// Career Twin Types
// ============================================

export interface GenerateTwinRequest {
  session_id?: string;
  resume_id?: string;
  target_role: string;
  industry?: string;
  job_description?: string;
  include_trends?: boolean;
  allow_cloud?: boolean;
}

export interface CareerTwin {
  target_role: string;
  match_score: number;
  readiness: 'strong' | 'close' | 'developing' | 'early';
  gaps: SkillGap[];
  trajectory: TrajectoryPoint[];
  recommendations: string[];
  strengths: string[];
}

export interface SkillGap {
  skill: string;
  current_level: 'none' | 'basic' | 'working' | 'proficient' | 'expert';
  required_level: 'none' | 'basic' | 'working' | 'proficient' | 'expert';
  priority: 'low' | 'medium' | 'high' | 'critical';
  weight: number;
}

export interface TrajectoryPoint {
  week: number;
  readiness: number;
  interview_score?: number;
}

export interface FutureTrends {
  trends: Trend[];
  generated_at: string;
}

export interface Trend {
  signal: string;
  impact: 'low' | 'medium' | 'high';
  affected_skills: string[];
  timeframe: string;
  source?: string;
}

export interface GenerateTwinResponse {
  session_id: string;
  career_twin: CareerTwin;
  future_trends?: FutureTrends;
  meta: ResponseMeta;
}

export interface FutureSkillsRequest {
  session_id?: string;
  target_role: string;
  focus_areas?: string[];
  allow_cloud?: boolean;
}

export interface FutureSkillsResponse {
  session_id: string;
  trends: FutureTrends;
  meta: ResponseMeta;
}

export interface CareerTwinResponse {
  session_id: string;
  career_twin?: CareerTwin;
  updated_at?: string;
}

// ============================================
// Company Research Types
// ============================================

export interface CompanyMatchRequest {
  session_id?: string;
  company: string;
  role: string;
  industry?: string;
  job_description?: string;
  allow_cloud?: boolean;
}

export interface CompanyAnalysis {
  profile: CompanyProfile;
  culture_signals: CultureSignal[];
  interview_pattern: InterviewPattern;
  fit: FitAnalysis;
  preparation_plan: PreparationStep[];
  sources: Source[];
}

export interface CompanyProfile {
  name: string;
  industry: string;
  size: string;
  founded?: string;
  headquarters?: string;
  description: string;
  tech_stack: string[];
  known_for: string[];
}

export interface CultureSignal {
  signal: string;
  evidence: string;
  confidence: number;
}

export interface InterviewPattern {
  typical_rounds: string[];
  focus_areas: string[];
  difficulty: string;
  timeline_weeks?: number;
}

export interface FitAnalysis {
  overall_fit: number;
  skill_alignment: number;
  culture_alignment: number;
  growth_potential: number;
  summary: string;
}

export interface PreparationStep {
  phase: string;
  focus: string;
  actions: string[];
  resources: string[];
  estimated_hours: number;
}

export interface Source {
  title: string;
  url: string;
  date: string;
  type: 'official' | 'news' | 'employee_review' | 'technical_blog' | 'other';
}

export interface CompanyMatchResponse {
  session_id: string;
  analysis: CompanyAnalysis;
  meta: ResponseMeta;
}

// ============================================
// Project Audit Types
// ============================================

export interface ProjectAuditRequest {
  session_id?: string;
  repositories: string[];
  target_role?: string;
  allow_cloud?: boolean;
}

export interface ProjectAuditResponse {
  session_id: string;
  portfolio: PortfolioEvaluation;
  meta: ResponseMeta;
}

export interface PortfolioEvaluation {
  projects: ProjectEvaluation[];
  overall_score: number;
  strengths: string[];
  gaps: string[];
  recommendations: string[];
  model?: string;
}

export interface ProjectEvaluation {
  repo_name: string;
  repo_url?: string;
  quality: ProjectQuality;
  summary: string;
  language?: string;
  stars?: number;
  forks?: number;
}

export interface ProjectQuality {
  documentation: number;
  testing: number;
  ci: number;
  structure: number;
  activity: number;
  maintainability: number;
}

// ============================================
// Interview Types
// ============================================

export type InterviewType = 'hr' | 'technical' | 'system_design' | 'behavioral' | 'hiring_manager' | 'adversarial';
export type InterviewMode = 'quick' | 'full_loop' | 'custom';
export type Difficulty = 'junior' | 'mid' | 'senior' | 'staff';

export interface StartInterviewRequest {
  session_id?: string;
  role: string;
  company?: string;
  interview_type: InterviewType;
  mode: InterviewMode;
  difficulty: Difficulty;
  rounds?: InterviewType[];
  max_questions?: number;
  adversarial_enabled?: boolean;
  focus_areas?: string[];
  allow_cloud?: boolean;
}

export interface InterviewQuestion {
  id: string;
  round: InterviewType;
  question: string;
  rationale: string;
  evaluation_criteria: string[];
  difficulty: Difficulty;
}

export interface InterviewSession {
  interview_id: string;
  status: 'active' | 'completed' | 'paused';
  role: string;
  company?: string;
  interview_type: InterviewType;
  mode: InterviewMode;
  difficulty: Difficulty;
  max_questions: number;
  current_question_index: number;
  answered: number;
}

export interface InterviewProgress {
  answered: number;
  total: number;
  remaining: number;
}

export interface StartInterviewResponse {
  session_id: string;
  interview_id: string;
  question: InterviewQuestion;
  session: InterviewSession;
  progress: InterviewProgress;
  meta: ResponseMeta;
}

export interface EvaluateAnswerRequest {
  session_id?: string;
  interview_id: string;
  answer: string;
  end_interview?: boolean;
  allow_cloud?: boolean;
}

export interface AnswerEvaluation {
  overall_score: number;
  scores: Record<string, number>;
  strengths: string[];
  gaps: string[];
  coaching: string[];
  red_flags: string[];
}

export interface Scorecard {
  aggregate_score: number;
  hire_recommendation: 'strong_hire' | 'hire' | 'lean_hire' | 'no_hire' | 'strong_no_hire';
  dimension_scores: Record<string, number>;
  summary: string;
  strengths: string[];
  concerns: string[];
}

export interface EvaluateAnswerResponse {
  session_id: string;
  interview_id: string;
  evaluation: AnswerEvaluation;
  next_question?: InterviewQuestion;
  progress: InterviewProgress;
  session: InterviewSession;
  scorecard?: Scorecard;
  complete: boolean;
  meta: ResponseMeta;
}

export interface InterviewHistoryItem {
  interview_id: string;
  session_id: string;
  role?: string;
  interview_type?: string;
  status: string;
  created_at: string;
}

export interface InterviewHistoryResponse {
  interviews: InterviewHistoryItem[];
}

export interface InterviewDetail {
  interview_id: string;
  session_id: string;
  role?: string;
  interview_type?: string;
  status: string;
  session: InterviewSession;
  questions: InterviewQuestionWithPayload[];
  evaluations: InterviewEvaluationWithPayload[];
}

export interface InterviewQuestionWithPayload {
  ordinal: number;
  question: string;
  payload: InterviewQuestion;
}

export interface InterviewEvaluationWithPayload {
  score: number;
  payload: AnswerEvaluation;
}

// ============================================
// Roadmap Types
// ============================================

export interface GenerateRoadmapRequest {
  session_id?: string;
  target_role?: string;
  horizon_weeks?: number;
  hours_per_week?: number;
  focus_areas?: string[];
  allow_cloud?: boolean;
}

export interface Roadmap {
  target_role: string;
  horizon_weeks: number;
  hours_per_week: number;
  phases: RoadmapPhase[];
  milestones: Milestone[];
  total_hours: number;
}

export interface RoadmapPhase {
  order: number;
  name: string;
  duration_weeks: number;
  objectives: string[];
  skills: string[];
  projects: string[];
  resources: string[];
  success_metrics: string[];
  estimated_hours: number;
}

export interface Milestone {
  week: number;
  title: string;
  outcome: string;
}

export interface GenerateRoadmapResponse {
  session_id: string;
  roadmap: Roadmap;
  meta: ResponseMeta;
}

export interface RoadmapResponse {
  session_id: string;
  roadmap?: Roadmap;
  created_at?: string;
}

// ============================================
// Report Types
// ============================================

export interface GenerateReportRequest {
  session_id?: string;
  allow_cloud?: boolean;
}

export interface FinalReport {
  candidate_name: string;
  overall_readiness: number;
  executive_summary: string;
  strengths: string[];
  gaps: string[];
  top_actions: string[];
  sections: ReportSection[];
}

export interface ReportSection {
  stage: string;
  status: 'complete' | 'partial' | 'missing';
  summary: string;
  findings: string[];
  reason?: string;
}

export interface GenerateReportResponse {
  session_id: string;
  report: FinalReport;
  meta: ResponseMeta;
}

export interface ReportResponse {
  session_id: string;
  report?: FinalReport;
  created_at?: string;
}

// ============================================
// Session Types
// ============================================

export interface SessionDeleteResponse {
  session_id: string;
  deleted: boolean;
}

export interface DeleteDataResponse {
  deleted: boolean;
  detail: string;
}

// ============================================
// Health Types
// ============================================

export interface ProviderHealthOut {
  name: string;
  available: boolean;
  detail?: string;
  models: string[];
  fallback_used: boolean;
}

export interface HealthResponse {
  status: 'ok' | 'degraded';
  version: string;
  environment: string;
  database: string;
  providers: Record<string, ProviderHealthOut | null>;
  detail?: string;
}

export interface ReadinessResponse {
  ready: boolean;
  database: boolean;
  local_model: boolean;
  cloud_provider: string;
}

export interface ProvidersResponse {
  routing: string;
  local: ProviderHealthOut | null;
  cloud: ProviderHealthOut | null;
  cloud_preferred_tasks: string[];
  consent_default: boolean;
  redaction_enabled: boolean;
  ollama_model: string;
  adaption_model: string;
  adaption_configured: boolean;
}

// ============================================
// Utility Types
// ============================================

export type ApiErrorCode =
  | 'authentication_failed'
  | 'forbidden'
  | 'artifact_not_found'
  | 'session_not_found'
  | 'conflict'
  | 'validation_error'
  | 'unsupported_document'
  | 'document_too_large'
  | 'model_unavailable'
  | 'llm_output_error';

export interface ApiError {
  code: ApiErrorCode;
  message: string;
  details?: Record<string, unknown>;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}