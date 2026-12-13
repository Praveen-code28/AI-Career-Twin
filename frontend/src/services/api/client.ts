/**
 * Centralized API Client
 * Handles authentication, request/response processing, and error handling
 */

import axios, { type AxiosError, type AxiosInstance, type AxiosRequestConfig, type InternalAxiosRequestConfig } from 'axios';
import type {
  TokenResponse,
  ApiError,
  ErrorResponse,
  ProfileOut,
  ProfileUpdate,
  MemoryEntry,
  MemoryListResponse,
  DeleteDataResponse,
  UploadResumeResponse,
  UploadResumeMeta,
  ResumeAnalysis,
  AnalyzeResumeRequest,
  ATSAgentReport,
  AnalyzeResumeResponse,
  GenerateTwinRequest,
  GenerateTwinResponse,
  FutureSkillsRequest,
  FutureSkillsResponse,
  CareerTwinResponse,
  CareerTwin,
  SkillGap,
  FutureTrends,
  Trend,
  CompanyMatchRequest,
  CompanyMatchResponse,
  CompanyAnalysis,
  ProjectAuditRequest,
  ProjectAuditResponse,
  PortfolioEvaluation,
  ProjectEvaluation,
  ProjectQuality,
  StartInterviewRequest,
  StartInterviewResponse,
  EvaluateAnswerRequest,
  EvaluateAnswerResponse,
  InterviewQuestion,
  InterviewSession,
  InterviewProgress,
  AnswerEvaluation,
  Scorecard,
  InterviewHistoryItem,
  InterviewHistoryResponse,
  InterviewDetail,
  InterviewType,
  InterviewMode,
  Difficulty,
  GenerateRoadmapRequest,
  GenerateRoadmapResponse,
  RoadmapResponse,
  Roadmap,
  RoadmapPhase,
  Milestone,
  GenerateReportRequest,
  GenerateReportResponse,
  ReportResponse,
  FinalReport,
  ReportSection,
  SessionDeleteResponse,
  HealthResponse,
  ReadinessResponse,
  ProvidersResponse,
  ProviderHealthOut,
  UserOut,
} from '../../types/api';

// ============================================
// Configuration
// ============================================

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

const DEFAULT_TIMEOUT = 300000; // 5 minutes for AI operations

// ============================================
// Token Management
// ============================================

const TOKEN_KEY = 'careertwin_access_token';
const REFRESH_KEY = 'careertwin_refresh_token';

export const getAccessToken = (): string | null => {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem(TOKEN_KEY);
};

export const setAccessToken = (token: string): void => {
  if (typeof window === 'undefined') return;
  localStorage.setItem(TOKEN_KEY, token);
};

export const clearAccessToken = (): void => {
  if (typeof window === 'undefined') return;
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_KEY);
};

export const isAuthenticated = (): boolean => {
  return !!getAccessToken();
};

// ============================================
// Axios Instance
// ============================================

export const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: DEFAULT_TIMEOUT,
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: false, // We're using Bearer tokens, not cookies
});

// ============================================
// Request Interceptor - Add Auth Header
// ============================================

apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = getAccessToken();
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// ============================================
// Response Interceptor - Handle Errors
// ============================================

let isRefreshing = false;
let failedQueue: Array<{
  resolve: (value: unknown) => void;
  reject: (reason: unknown) => void;
}> = [];

const processQueue = (error: unknown, token: string | null = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
};

apiClient.interceptors.response.use(
  (response) => response.data,
  async (error: AxiosError<ErrorResponse>) => {
    const originalRequest = error.config as AxiosRequestConfig & { _retry?: boolean };

    // Handle 401 Unauthorized
    if (error.response?.status === 401 && !originalRequest._retry) {
      if (isRefreshing) {
        // Queue the request
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        }).then(() => {
          originalRequest._retry = true;
          return apiClient(originalRequest);
        });
      }

      originalRequest._retry = true;
      isRefreshing = true;

      // For now, we don't have a refresh token endpoint
      // Just clear the token and redirect to login
      clearAccessToken();

      // Only redirect if we're not already on a public page
      if (typeof window !== 'undefined' && !window.location.pathname.match(/^\/(sign-in|sign-up|forgot-password)/)) {
        window.location.href = '/sign-in';
      }

      isRefreshing = false;
      processQueue(error, null);
      return Promise.reject(error);
    }

    // Handle 403 Forbidden
    if (error.response?.status === 403) {
      // Clear token and redirect
      clearAccessToken();
      if (typeof window !== 'undefined') {
        window.location.href = '/sign-in';
      }
    }

    // Format error for consistent handling
    const apiError: ApiError = {
      code: (error.response?.data?.error?.code as ApiError['code']) || 'unknown_error',
      message: error.response?.data?.error?.message || error.message || 'An unexpected error occurred',
      details: error.response?.data?.error?.details,
    };

    return Promise.reject(apiError);
  }
);

// ============================================
// API Methods
// ============================================

// Type helper to unwrap axios response (interceptor returns response.data)
type UnwrapPromise<T> = T extends Promise<infer U> ? U : T;
type ApiResponse<T> = Promise<T>;

export const api = {
  // Authentication
  auth: {
    register: (data: { email: string; password: string; full_name?: string }): ApiResponse<TokenResponse> =>
      apiClient.post<TokenResponse>('/auth/register', data) as unknown as ApiResponse<TokenResponse>,

    login: (data: { email: string; password: string }): ApiResponse<TokenResponse> =>
      apiClient.post<TokenResponse>('/auth/login', data) as unknown as ApiResponse<TokenResponse>,

    me: (): ApiResponse<UserOut> =>
      apiClient.get<UserOut>('/auth/me') as unknown as ApiResponse<UserOut>,
  },

  // Profile
  profile: {
    get: (): ApiResponse<ProfileOut> =>
      apiClient.get<ProfileOut>('/profile') as unknown as ApiResponse<ProfileOut>,

    update: (data: ProfileUpdate): ApiResponse<ProfileOut> =>
      apiClient.patch<ProfileOut>('/profile', data) as unknown as ApiResponse<ProfileOut>,

    getMemory: (params?: { session_id?: string; limit?: number }): ApiResponse<MemoryListResponse> =>
      apiClient.get<MemoryListResponse>('/memory', { params }) as unknown as ApiResponse<MemoryListResponse>,

    deleteAccount: (): ApiResponse<DeleteDataResponse> =>
      apiClient.delete<DeleteDataResponse>('/me') as unknown as ApiResponse<DeleteDataResponse>,
  },

  // Resume
  resume: {
    upload: (file: File, options?: { target_role?: string; session_id?: string; allow_cloud?: boolean }): ApiResponse<UploadResumeResponse> => {
      const formData = new FormData();
      formData.append('file', file);
      if (options?.target_role) formData.append('target_role', options.target_role);
      if (options?.session_id) formData.append('session_id', options.session_id);
      if (options?.allow_cloud !== undefined) formData.append('allow_cloud', String(options.allow_cloud));

      return apiClient.post<UploadResumeResponse>('/upload_resume', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 600000,
      }) as unknown as ApiResponse<UploadResumeResponse>;
    },

    analyze: (data: AnalyzeResumeRequest): ApiResponse<AnalyzeResumeResponse> =>
      apiClient.post<AnalyzeResumeResponse>('/analyze_resume', data) as unknown as ApiResponse<AnalyzeResumeResponse>,
  },

  // Career Twin
  career: {
    generateTwin: (data: GenerateTwinRequest): ApiResponse<GenerateTwinResponse> =>
      apiClient.post<GenerateTwinResponse>('/generate_twin', data) as unknown as ApiResponse<GenerateTwinResponse>,

    futureSkills: (data: FutureSkillsRequest): ApiResponse<FutureSkillsResponse> =>
      apiClient.post<FutureSkillsResponse>('/future_skills', data) as unknown as ApiResponse<FutureSkillsResponse>,

    getCareerTwin: (session_id: string): ApiResponse<CareerTwinResponse> =>
      apiClient.get<CareerTwinResponse>('/career_twin', { params: { session_id } }) as unknown as ApiResponse<CareerTwinResponse>,
  },

  // Company Research
  company: {
    match: (data: CompanyMatchRequest): ApiResponse<CompanyMatchResponse> =>
      apiClient.post<CompanyMatchResponse>('/company_match', data) as unknown as ApiResponse<CompanyMatchResponse>,
  },

  // Project Audit
  project: {
    audit: (data: ProjectAuditRequest): ApiResponse<ProjectAuditResponse> =>
      apiClient.post<ProjectAuditResponse>('/project_audit', data) as unknown as ApiResponse<ProjectAuditResponse>,
  },

  // Interviews
  interviews: {
    start: (data: StartInterviewRequest): ApiResponse<StartInterviewResponse> =>
      apiClient.post<StartInterviewResponse>('/start_interview', data) as unknown as ApiResponse<StartInterviewResponse>,

    evaluateAnswer: (data: EvaluateAnswerRequest): ApiResponse<EvaluateAnswerResponse> =>
      apiClient.post<EvaluateAnswerResponse>('/evaluate_answer', data) as unknown as ApiResponse<EvaluateAnswerResponse>,

    list: (): ApiResponse<InterviewHistoryResponse> =>
      apiClient.get<InterviewHistoryResponse>('/interviews') as unknown as ApiResponse<InterviewHistoryResponse>,

    get: (interview_id: string): ApiResponse<InterviewDetail> =>
      apiClient.get<InterviewDetail>(`/interviews/${interview_id}`) as unknown as ApiResponse<InterviewDetail>,
  },

  // Roadmap
  roadmap: {
    generate: (data: GenerateRoadmapRequest): ApiResponse<GenerateRoadmapResponse> =>
      apiClient.post<GenerateRoadmapResponse>('/generate_roadmap', data) as unknown as ApiResponse<GenerateRoadmapResponse>,

    get: (session_id?: string): ApiResponse<RoadmapResponse> =>
      apiClient.get<RoadmapResponse>('/roadmaps', { params: { session_id } }) as unknown as ApiResponse<RoadmapResponse>,
  },

  // Reports
  reports: {
    generate: (data: GenerateReportRequest): ApiResponse<GenerateReportResponse> =>
      apiClient.post<GenerateReportResponse>('/generate_report', data) as unknown as ApiResponse<GenerateReportResponse>,

    get: (session_id?: string): ApiResponse<ReportResponse> =>
      apiClient.get<ReportResponse>('/reports', { params: { session_id } }) as unknown as ApiResponse<ReportResponse>,
  },

  // Sessions
  sessions: {
    delete: (session_id: string) =>
      apiClient.delete<SessionDeleteResponse>(`/sessions/${session_id}`),
  },

  // System
  system: {
    health: () => apiClient.get<HealthResponse>('/health'),
    ready: () => apiClient.get<ReadinessResponse>('/ready'),
    providers: () => apiClient.get<ProvidersResponse>('/providers'),
  },
};

// ============================================
// Type Re-exports for convenience
// ============================================

export type {
  ProfileOut,
  ProfileUpdate,
  MemoryEntry,
  MemoryListResponse,
  DeleteDataResponse,
  UploadResumeResponse,
  UploadResumeMeta,
  ResumeAnalysis,
  AnalyzeResumeRequest,
  ATSAgentReport,
  AnalyzeResumeResponse,
  GenerateTwinRequest,
  GenerateTwinResponse,
  FutureSkillsRequest,
  FutureSkillsResponse,
  CareerTwinResponse,
  CareerTwin,
  SkillGap,
  FutureTrends,
  Trend,
  CompanyMatchRequest,
  CompanyMatchResponse,
  CompanyAnalysis,
  ProjectAuditRequest,
  ProjectAuditResponse,
  PortfolioEvaluation,
  ProjectEvaluation,
  ProjectQuality,
  StartInterviewRequest,
  StartInterviewResponse,
  EvaluateAnswerRequest,
  EvaluateAnswerResponse,
  InterviewQuestion,
  InterviewSession,
  InterviewProgress,
  AnswerEvaluation,
  Scorecard,
  InterviewHistoryItem,
  InterviewHistoryResponse,
  InterviewDetail,
  InterviewType,
  InterviewMode,
  Difficulty,
  GenerateRoadmapRequest,
  GenerateRoadmapResponse,
  RoadmapResponse,
  Roadmap,
  RoadmapPhase,
  Milestone,
  GenerateReportRequest,
  GenerateReportResponse,
  ReportResponse,
  FinalReport,
  ReportSection,
  SessionDeleteResponse,
  HealthResponse,
  ReadinessResponse,
  ProvidersResponse,
  ProviderHealthOut,
  UserOut,
  TokenResponse,
  ApiError,
} from '../../types/api';