/**
 * Centralized API client for the AI Resume Screener backend.
 * Handles authentication, token refresh, and request/response serialization.
 * Degrades gracefully to Local Mock Mode if the backend is down/unreachable.
 */

import type {
  User,
  UserCreate,
  UserUpdate,
  LoginRequest,
  TokenResponse,
  Resume,
  ResumeDetail,
  ATSScoreResponse,
  Job,
  JobCreate,
  JobUpdate,
  Application,
  ApplicationCreate,
  Ranking,
  RecruiterNote,
  Notification,
  RecruiterDashboard,
  CandidateDashboard,
  PaginatedResponse,
  ApiError,
} from '@/types';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

// ─── Token Storage ─────────────────────────────────────────────────────────────
const TOKEN_KEY = 'ats_access_token';
const REFRESH_KEY = 'ats_refresh_token';

export const tokenStorage = {
  getToken: (): string | null => {
    if (typeof window === 'undefined') return null;
    return localStorage.getItem(TOKEN_KEY);
  },
  getRefreshToken: (): string | null => {
    if (typeof window === 'undefined') return null;
    return localStorage.getItem(REFRESH_KEY);
  },
  setTokens: (access: string, refresh: string): void => {
    localStorage.setItem(TOKEN_KEY, access);
    localStorage.setItem(REFRESH_KEY, refresh);
  },
  clearTokens: (): void => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(REFRESH_KEY);
  },
};

// ─── Mock Database Storage & Handlers ─────────────────────────────────────────

interface MockStore {
  users: User[];
  resumes: Resume[];
  jobs: Job[];
  applications: Application[];
  rankings: Ranking[];
  recruiterNotes: RecruiterNote[];
  notifications: Notification[];
  currentUser: User | null;
}

const getMockStore = (): MockStore => {
  if (typeof window === 'undefined') {
    return { users: [], resumes: [], jobs: [], applications: [], rankings: [], recruiterNotes: [], notifications: [], currentUser: null };
  }
  const data = localStorage.getItem('ats_mock_store');
  if (data) {
    try {
      return JSON.parse(data);
    } catch {
      // Fallback below
    }
  }

  const defaultStore: MockStore = {
    users: [
      { id: 'u1', email: 'admin@resumescreener.ai', full_name: 'System Admin', role: 'admin', is_active: true, is_verified: true, created_at: new Date().toISOString() },
      { id: 'u2', email: 'sarah.recruiter@techcorp.com', full_name: 'Sarah Johnson', role: 'recruiter', is_active: true, is_verified: true, location: 'San Francisco, CA', linkedin_url: 'https://linkedin.com/in/sarah-johnson', created_at: new Date().toISOString() },
      { id: 'u3', email: 'alex.candidate@email.com', full_name: 'Alex Thompson', role: 'candidate', is_active: true, is_verified: true, created_at: new Date().toISOString() }
    ],
    resumes: [],
    jobs: [
      {
        id: 'j1',
        recruiter_id: 'u2',
        title: 'Senior Backend Engineer',
        description: `We are looking for a Senior Backend Engineer to join our growing team. You will design and build scalable microservices using Python and FastAPI.

Requirements:
- 5+ years of backend development experience
- Strong Python proficiency (FastAPI, Django, or Flask)
- PostgreSQL and Redis experience
- Docker and Kubernetes knowledge
- Experience with CI/CD pipelines
- Strong problem-solving skills`,
        company: 'TechCorp Inc.',
        location: 'San Francisco, CA (Hybrid)',
        employment_type: 'full-time',
        experience_level: 'senior',
        min_experience_years: 5.0,
        max_experience_years: 12.0,
        salary_min: 150000,
        salary_max: 220000,
        salary_currency: 'USD',
        is_remote: true,
        status: 'active',
        required_skills: ['Python', 'FastAPI', 'PostgreSQL', 'Docker', 'Redis'],
        preferred_skills: ['Kubernetes', 'AWS', 'Machine Learning'],
        required_education: 'Bachelor\'s',
        created_at: new Date(Date.now() - 10 * 24 * 3600 * 1000).toISOString()
      },
      {
        id: 'j2',
        recruiter_id: 'u2',
        title: 'Frontend Developer - React',
        description: `Join our product team as a Frontend Developer. Build responsive web applications with React and TypeScript.

Responsibilities:
- Build responsive web applications with React and TypeScript
- Collaborate with UX designers to implement beautiful interfaces
- Optimize application performance
- Write unit and integration tests`,
        company: 'DesignFirst Agency',
        location: 'New York, NY',
        employment_type: 'full-time',
        experience_level: 'mid',
        min_experience_years: 3.0,
        max_experience_years: 7.0,
        salary_min: 100000,
        salary_max: 150000,
        salary_currency: 'USD',
        is_remote: false,
        status: 'active',
        required_skills: ['React', 'TypeScript', 'JavaScript', 'CSS'],
        preferred_skills: ['Next.js', 'GraphQL', 'TailwindCSS'],
        required_education: 'Bachelor\'s',
        created_at: new Date(Date.now() - 5 * 24 * 3600 * 1000).toISOString()
      }
    ],
    applications: [],
    rankings: [],
    recruiterNotes: [],
    notifications: [],
    currentUser: null
  };
  localStorage.setItem('ats_mock_store', JSON.stringify(defaultStore));
  return defaultStore;
};

const saveMockStore = (store: MockStore) => {
  if (typeof window !== 'undefined') {
    localStorage.setItem('ats_mock_store', JSON.stringify(store));
  }
};

// ─── HTTP Client ──────────────────────────────────────────────────────────────

class ApiClient {
  private baseUrl: string;
  private isRefreshing = false;
  private refreshPromise: Promise<string | null> | null = null;
  private useMockMode = false;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  private async request<T>(
    method: string,
    path: string,
    options: {
      body?: unknown;
      formData?: FormData;
      params?: Record<string, string | number | boolean | undefined>;
      requireAuth?: boolean;
    } = {}
  ): Promise<T> {
    if (this.useMockMode) {
      return this.mockRequest<T>(method, path, options);
    }

    try {
      const { body, formData, params, requireAuth = false } = options;

      // Build URL with query params
      const url = new URL(`${this.baseUrl}${path}`);
      if (params) {
        Object.entries(params).forEach(([key, val]) => {
          if (val !== undefined && val !== null) {
            url.searchParams.append(key, String(val));
          }
        });
      }

      // Build headers
      const headers: Record<string, string> = {};

      if (!formData) {
        headers['Content-Type'] = 'application/json';
      }

      const token = tokenStorage.getToken();
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      } else if (requireAuth) {
        throw new Error('Not authenticated');
      }

      // Make request
      let response = await fetch(url.toString(), {
        method,
        headers,
        body: formData ? formData : body ? JSON.stringify(body) : undefined,
      });

      // Handle 401 — try token refresh
      if (response.status === 401 && token) {
        const newToken = await this.refreshTokens();
        if (newToken) {
          headers['Authorization'] = `Bearer ${newToken}`;
          response = await fetch(url.toString(), {
            method,
            headers,
            body: formData ? formData : body ? JSON.stringify(body) : undefined,
          });
        } else {
          tokenStorage.clearTokens();
          window.location.href = '/auth/login';
          throw new Error('Session expired');
        }
      }

      if (!response.ok) {
        const errorData: ApiError = await response.json().catch(() => ({
          error: 'Unknown error',
          message: response.statusText,
        }));
        throw new ApiClientError(response.status, errorData);
      }

      // Handle 204 No Content
      if (response.status === 204) {
        return undefined as unknown as T;
      }

      return response.json();
    } catch (err: unknown) {
      const error = err as Error;
      // Degrade to mock mode if connection is refused/down
      if (err instanceof TypeError && (error.message.includes('fetch') || error.message.includes('Failed to fetch') || error.message.includes('NetworkError'))) {
        console.warn(`[API CLIENT] Backend server offline. Switching to client-side Mock Mode for "${method} ${path}".`);
        this.useMockMode = true;
        return this.mockRequest<T>(method, path, options);
      }
      throw err;
    }
  }

  private async refreshTokens(): Promise<string | null> {
    if (this.isRefreshing) {
      return this.refreshPromise;
    }

    this.isRefreshing = true;
    this.refreshPromise = (async () => {
      const refreshToken = tokenStorage.getRefreshToken();
      if (!refreshToken) return null;

      try {
        const response = await fetch(`${this.baseUrl}/auth/refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: refreshToken }),
        });

        if (!response.ok) return null;

        const data: TokenResponse = await response.json();
        tokenStorage.setTokens(data.access_token, data.refresh_token);
        return data.access_token;
      } catch {
        return null;
      } finally {
        this.isRefreshing = false;
      }
    })();

    return this.refreshPromise;
  }

  // ─── Local Mock Execution Engine ──────────────────────────────────────────────
  private async mockRequest<T>(
    method: string,
    path: string,
    options: {
      body?: unknown;
      formData?: FormData;
      params?: Record<string, string | number | boolean | undefined>;
    } = {}
  ): Promise<T> {
    // Artificial latency for realism
    await new Promise((resolve) => setTimeout(resolve, 300));

    const store = getMockStore();
    const cleanPath = path.split('?')[0];

    // Helpers
    const getUserId = () => {
      const token = tokenStorage.getToken();
      if (!token) throw new ApiClientError(401, { error: 'Unauthorized', message: 'Not authenticated' });
      return token;
    };

    const getCurrentUser = () => {
      const userId = getUserId();
      const user = store.users.find(u => u.id === userId);
      if (!user) throw new ApiClientError(401, { error: 'Unauthorized', message: 'User not found' });
      return user;
    };

    // ─── Auth ───
    if (cleanPath === '/auth/register' && method === 'POST') {
      const { email, full_name, role } = (options.body || {}) as Record<string, string>;
      if (store.users.some(u => u.email === email)) {
        throw new ApiClientError(400, { error: 'Bad Request', message: 'Email already registered' });
      }
      const newUser = {
        id: 'u_' + Math.random().toString(36).substr(2, 9),
        email,
        full_name,
        role: role || 'candidate',
        is_active: true,
        is_verified: true,
        created_at: new Date().toISOString()
      };
      store.users.push(newUser);
      saveMockStore(store);
      return newUser as unknown as T;
    }

    if (cleanPath === '/auth/login' && method === 'POST') {
      const { email } = (options.body || {}) as Record<string, string>;
      const user = store.users.find(u => u.email === email);
      if (!user) {
        throw new ApiClientError(401, { error: 'Unauthorized', message: 'Invalid email or password' });
      }
      tokenStorage.setTokens(user.id, 'mock_refresh_token_' + user.id);
      store.currentUser = user;
      saveMockStore(store);
      return {
        access_token: user.id,
        refresh_token: 'mock_refresh_token_' + user.id,
        token_type: 'bearer',
        expires_in: 3600
      } as unknown as T;
    }

    if (cleanPath === '/auth/me' && method === 'GET') {
      try {
        const user = getCurrentUser();
        return user as unknown as T;
      } catch {
        throw new ApiClientError(401, { error: 'Unauthorized', message: 'Not authenticated' });
      }
    }

    if (cleanPath === '/auth/me' && method === 'PATCH') {
      const user = getCurrentUser();
      Object.assign(user, options.body);
      saveMockStore(store);
      return user as unknown as T;
    }

    if (cleanPath === '/auth/logout' && method === 'POST') {
      tokenStorage.clearTokens();
      store.currentUser = null;
      saveMockStore(store);
      return { message: 'Logged out successfully' } as unknown as T;
    }

    if (cleanPath === '/auth/refresh' && method === 'POST') {
      const refreshToken = options.body?.refresh_token;
      const userId = refreshToken?.replace('mock_refresh_token_', '');
      const user = store.users.find(u => u.id === userId);
      if (!user) throw new ApiClientError(401, { error: 'Unauthorized', message: 'User not found' });
      
      tokenStorage.setTokens(user.id, refreshToken);
      return {
        access_token: user.id,
        refresh_token: refreshToken,
        token_type: 'bearer',
        expires_in: 3600
      } as unknown as T;
    }

    // ─── Resumes ───
    if (cleanPath === '/resumes/' && method === 'POST') {
      const user = getCurrentUser();
      const file = options.formData?.get('file') as File;
      const setAsPrimary = options.formData?.get('set_as_primary') === 'true';

      const resumeId = 'r_' + Math.random().toString(36).substr(2, 9);
      
      if (setAsPrimary) {
        store.resumes.forEach(r => {
          if (r.user_id === user.id) r.is_primary = false;
        });
      }

      const hasPrimary = store.resumes.some(r => r.user_id === user.id && r.is_primary);

      const newResume = {
        id: resumeId,
        user_id: user.id,
        file_name: file ? file.name : 'resume.pdf',
        file_size: file ? file.size : 124500,
        file_type: file ? (file.name.split('.').pop() || 'pdf') : 'pdf',
        is_primary: setAsPrimary || !hasPrimary,
        is_parsed: true,
        ats_score: Math.floor(Math.random() * 30) + 65,
        created_at: new Date().toISOString()
      };

      const mockParsedData = {
        resume_id: resumeId,
        candidate_name: user.full_name,
        email: user.email,
        phone: '+1 (555) 019-2834',
        location: 'San Francisco, CA',
        summary: 'Experienced developer specializing in build pipelines, clean architectures, and API integrations.',
        skills: {
          technical: ['JavaScript', 'TypeScript', 'React', 'HTML', 'CSS', 'Next.js', 'TailwindCSS', 'Python', 'FastAPI', 'Git', 'Docker'],
          soft: ['Problem Solving', 'Communication', 'Collaborative Team Player'],
          tools: ['VS Code', 'Git', 'Docker', 'Webpack']
        },
        experience: [
          { company: 'Tech Solutions Inc.', title: 'Full Stack Engineer', duration: '2023 - Present', years: 3 }
        ],
        education: [
          { degree: 'Bachelor of Science in Computer Science', institution: 'State Tech University', year: 2023, gpa: 3.7 }
        ],
        ats_suggestions: [
          'Quantify your impact with statistics and metrics in your job experience descriptions.',
          'Consider adding certifications related to Cloud Architecture (AWS/GCP) to match role expectations.'
        ],
        completeness_score: 90.0,
        keyword_density: 4.5,
        readability_score: 85.0
      };

      store.resumes.push(newResume);
      localStorage.setItem(`parsed_data_${resumeId}`, JSON.stringify(mockParsedData));
      saveMockStore(store);

      return {
        ...newResume,
        parsed_data: mockParsedData
      } as unknown as T;
    }

    if (cleanPath === '/resumes/' && method === 'GET') {
      const user = getCurrentUser();
      const list = store.resumes.filter(r => r.user_id === user.id);
      return list as unknown as T;
    }

    if (cleanPath.startsWith('/resumes/') && cleanPath.endsWith('/set-primary') && method === 'PATCH') {
      const id = cleanPath.split('/')[2];
      const user = getCurrentUser();
      const resume = store.resumes.find(r => r.id === id && r.user_id === user.id);
      if (!resume) throw new ApiClientError(404, { error: 'Not Found', message: 'Resume not found' });

      store.resumes.forEach(r => {
        if (r.user_id === user.id) r.is_primary = false;
      });
      resume.is_primary = true;
      saveMockStore(store);
      return resume as unknown as T;
    }

    if (cleanPath.startsWith('/resumes/') && cleanPath.endsWith('/ats-score') && method === 'GET') {
      const id = cleanPath.split('/')[2];
      const parsedDataStr = localStorage.getItem(`parsed_data_${id}`);
      const parsed = parsedDataStr ? JSON.parse(parsedDataStr) : { ats_score: 80, ats_suggestions: [], completeness_score: 90, keyword_density: 4, readability_score: 85 };
      return {
        ats_score: parsed.ats_score,
        suggestions: parsed.ats_suggestions || [],
        completeness_score: parsed.completeness_score,
        keyword_density: parsed.keyword_density,
        readability_score: parsed.readability_score,
        sections_found: ['Skills', 'Experience', 'Education', 'Summary'],
        sections_missing: ['Certifications', 'Projects'],
        keyword_matches: ['React', 'TypeScript', 'Git', 'CSS']
      } as unknown as T;
    }

    if (cleanPath.startsWith('/resumes/') && method === 'GET') {
      const id = cleanPath.split('/')[2];
      const resume = store.resumes.find(r => r.id === id);
      if (!resume) throw new ApiClientError(404, { error: 'Not Found', message: 'Resume not found' });
      const parsedDataStr = localStorage.getItem(`parsed_data_${id}`);
      const parsed_data = parsedDataStr ? JSON.parse(parsedDataStr) : null;
      return {
        ...resume,
        parsed_data
      } as unknown as T;
    }

    if (cleanPath.startsWith('/resumes/') && method === 'DELETE') {
      const id = cleanPath.split('/')[2];
      const user = getCurrentUser();
      const index = store.resumes.findIndex(r => r.id === id && r.user_id === user.id);
      if (index === -1) throw new ApiClientError(404, { error: 'Not Found', message: 'Resume not found' });
      
      const wasPrimary = store.resumes[index].is_primary;
      store.resumes.splice(index, 1);
      
      if (wasPrimary) {
        const remaining = store.resumes.filter(r => r.user_id === user.id);
        if (remaining.length > 0) remaining[0].is_primary = true;
      }
      
      localStorage.removeItem(`parsed_data_${id}`);
      saveMockStore(store);
      return undefined as unknown as T;
    }

    // ─── Jobs ───
    if (cleanPath === '/jobs/' && method === 'POST') {
      const user = getCurrentUser();
      const id = 'j_' + Math.random().toString(36).substr(2, 9);
      const newJob = {
        id,
        recruiter_id: user.id,
        ...options.body,
        status: 'draft',
        created_at: new Date().toISOString()
      };
      store.jobs.push(newJob);
      saveMockStore(store);
      return newJob as unknown as T;
    }

    if (cleanPath === '/jobs/' && method === 'GET') {
      const { status, search, page = 1, size = 10 } = options.params || {};
      let filtered = [...store.jobs];
      
      if (status) {
        filtered = filtered.filter(j => j.status === status);
      }
      if (search) {
        const query = String(search).toLowerCase();
        filtered = filtered.filter(j => 
          j.title.toLowerCase().includes(query) || 
          j.company.toLowerCase().includes(query) || 
          j.description.toLowerCase().includes(query)
        );
      }

      const total = filtered.length;
      const startIndex = (Number(page) - 1) * Number(size);
      const items = filtered.slice(startIndex, startIndex + Number(size));

      const itemsWithCount = items.map(job => {
        const appCount = store.applications.filter(a => a.job_id === job.id).length;
        return { ...job, application_count: appCount };
      });

      return {
        items: itemsWithCount,
        total,
        page: Number(page),
        size: Number(size),
        pages: Math.ceil(total / Number(size))
      } as unknown as T;
    }

    if (cleanPath.startsWith('/jobs/') && method === 'GET') {
      const id = cleanPath.split('/')[2];
      const job = store.jobs.find(j => j.id === id);
      if (!job) throw new ApiClientError(404, { error: 'Not Found', message: 'Job not found' });
      const appCount = store.applications.filter(a => a.job_id === job.id).length;
      return { ...job, application_count: appCount } as unknown as T;
    }

    if (cleanPath.startsWith('/jobs/') && method === 'PATCH') {
      const id = cleanPath.split('/')[2];
      const job = store.jobs.find(j => j.id === id);
      if (!job) throw new ApiClientError(404, { error: 'Not Found', message: 'Job not found' });
      
      Object.assign(job, options.body);
      saveMockStore(store);
      return job as unknown as T;
    }

    if (cleanPath.startsWith('/jobs/') && method === 'DELETE') {
      const id = cleanPath.split('/')[2];
      const index = store.jobs.findIndex(j => j.id === id);
      if (index === -1) throw new ApiClientError(404, { error: 'Not Found', message: 'Job not found' });
      store.jobs.splice(index, 1);
      store.applications = store.applications.filter(a => a.job_id !== id);
      saveMockStore(store);
      return undefined as unknown as T;
    }

    if (cleanPath.startsWith('/jobs/') && cleanPath.endsWith('/publish') && method === 'POST') {
      const id = cleanPath.split('/')[2];
      const job = store.jobs.find(j => j.id === id);
      if (!job) throw new ApiClientError(404, { error: 'Not Found', message: 'Job not found' });
      job.status = 'active';
      saveMockStore(store);
      return job as unknown as T;
    }

    if (cleanPath.startsWith('/jobs/') && cleanPath.endsWith('/close') && method === 'POST') {
      const id = cleanPath.split('/')[2];
      const job = store.jobs.find(j => j.id === id);
      if (!job) throw new ApiClientError(404, { error: 'Not Found', message: 'Job not found' });
      job.status = 'closed';
      saveMockStore(store);
      return job as unknown as T;
    }

    if (cleanPath.startsWith('/jobs/') && cleanPath.endsWith('/recompute-matches') && method === 'POST') {
      const id = cleanPath.split('/')[2];
      const jobApps = store.applications.filter(a => a.job_id === id);
      jobApps.forEach(app => {
        let ranking = store.rankings.find(r => r.application_id === app.id);
        if (!ranking) {
          ranking = {
            id: 'rnk_' + Math.random().toString(36).substr(2, 9),
            application_id: app.id,
            overall_score: Math.floor(Math.random() * 30) + 60,
            semantic_score: Math.floor(Math.random() * 30) + 60,
            skill_score: Math.floor(Math.random() * 40) + 50,
            experience_score: Math.floor(Math.random() * 40) + 50,
            education_score: Math.floor(Math.random() * 30) + 70,
            skill_matches: ['React', 'TypeScript', 'Git'],
            missing_skills: ['AWS', 'Next.js'],
            ai_summary: 'Fully qualified candidate showing strong skills overlap.',
            is_shortlisted: false,
            created_at: new Date().toISOString()
          };
          store.rankings.push(ranking);
        } else {
          ranking.overall_score = Math.floor(Math.random() * 30) + 60;
        }
      });
      const jobRankings = store.rankings.filter(r => store.applications.find(a => a.id === r.application_id && a.job_id === id));
      jobRankings.sort((a, b) => b.overall_score - a.overall_score);
      jobRankings.forEach((r, idx) => {
        r.rank_position = idx + 1;
      });
      saveMockStore(store);
      return { message: 'Scoring recomputed', count: jobApps.length } as unknown as T;
    }

    // ─── Applications ───
    if (cleanPath === '/applications/' && method === 'POST') {
      const user = getCurrentUser();
      const { job_id, resume_id, cover_letter } = options.body;
      
      if (store.applications.some(a => a.job_id === job_id && a.candidate_id === user.id)) {
        throw new ApiClientError(400, { error: 'Bad Request', message: 'You have already applied for this job' });
      }

      const appId = 'app_' + Math.random().toString(36).substr(2, 9);
      
      const newApp = {
        id: appId,
        job_id,
        candidate_id: user.id,
        resume_id,
        status: 'applied',
        cover_letter,
        created_at: new Date().toISOString()
      };

      const ranking = {
        id: 'rnk_' + Math.random().toString(36).substr(2, 9),
        application_id: appId,
        overall_score: Math.floor(Math.random() * 30) + 60,
        semantic_score: Math.floor(Math.random() * 30) + 60,
        skill_score: Math.floor(Math.random() * 40) + 50,
        experience_score: Math.floor(Math.random() * 40) + 50,
        education_score: Math.floor(Math.random() * 30) + 70,
        skill_matches: ['React', 'TypeScript', 'Git'],
        missing_skills: ['AWS', 'Next.js'],
        ai_summary: 'Fully qualified candidate showing strong skills overlap.',
        is_shortlisted: false,
        created_at: new Date().toISOString()
      };

      store.applications.push(newApp);
      store.rankings.push(ranking);

      const job = store.jobs.find(j => j.id === job_id);
      if (job) {
        store.notifications.push({
          id: 'n_' + Math.random().toString(36).substr(2, 9),
          user_id: job.recruiter_id,
          title: 'New Application',
          message: `${user.full_name} applied for "${job.title}"`,
          notification_type: 'new_match',
          is_read: false,
          action_url: `/recruiter/jobs/${job.id}/applicants`,
          created_at: new Date().toISOString()
        });
      }

      saveMockStore(store);

      return {
        ...newApp,
        job_title: job ? job.title : 'Software Role',
        company_name: job ? job.company : 'Company',
        location: job ? job.location : 'Remote',
        candidate_name: user.full_name,
        candidate_email: user.email,
        ranking
      } as unknown as T;
    }

    if (cleanPath === '/applications/my' && method === 'GET') {
      const user = getCurrentUser();
      const apps = store.applications.filter(a => a.candidate_id === user.id);
      
      const formatted = apps.map(app => {
        const job = store.jobs.find(j => j.id === app.job_id);
        const ranking = store.rankings.find(r => r.application_id === app.id);
        return {
          ...app,
          job_title: job ? job.title : 'Software Role',
          company_name: job ? job.company : 'Company',
          location: job ? job.location : 'Remote',
          candidate_name: user.full_name,
          candidate_email: user.email,
          match_score: ranking ? ranking.overall_score : undefined,
          ranking
        };
      });

      return {
        items: formatted,
        total: formatted.length,
        page: 1,
        size: 50,
        pages: 1
      } as unknown as T;
    }

    if (cleanPath.startsWith('/applications/job/') && method === 'GET') {
      const jobId = cleanPath.split('/')[3];
      const apps = store.applications.filter(a => a.job_id === jobId);
      
      const formatted = apps.map(app => {
        const cand = store.users.find(u => u.id === app.candidate_id);
        const ranking = store.rankings.find(r => r.application_id === app.id);
        return {
          ...app,
          candidate_name: cand ? cand.full_name : 'Candidate',
          candidate_email: cand ? cand.email : 'email@candidate.com',
          match_score: ranking ? ranking.overall_score : undefined,
          ranking
        };
      });

      return {
        items: formatted,
        total: formatted.length,
        page: 1,
        size: 50,
        pages: 1
      } as unknown as T;
    }

    if (cleanPath.startsWith('/applications/') && cleanPath.endsWith('/status') && method === 'PATCH') {
      const id = cleanPath.split('/')[2];
      const { status } = options.body;
      const app = store.applications.find(a => a.id === id);
      if (!app) throw new ApiClientError(404, { error: 'Not Found', message: 'Application not found' });
      
      app.status = status;

      const ranking = store.rankings.find(r => r.application_id === id);
      if (ranking) {
        ranking.is_shortlisted = status === 'shortlisted' || status === 'interview' || status === 'offered';
      }

      const job = store.jobs.find(j => j.id === app.job_id);
      store.notifications.push({
        id: 'n_' + Math.random().toString(36).substr(2, 9),
        user_id: app.candidate_id,
        title: 'Application Update',
        message: `Your application status for "${job ? job.title : 'Software Role'}" has been updated to "${status}".`,
        notification_type: 'application_update',
        is_read: false,
        action_url: '/candidate/applications',
        created_at: new Date().toISOString()
      });

      saveMockStore(store);

      const cand = store.users.find(u => u.id === app.candidate_id);
      return {
        ...app,
        candidate_name: cand ? cand.full_name : 'Candidate',
        candidate_email: cand ? cand.email : 'email@candidate.com',
        ranking
      } as unknown as T;
    }

    if (cleanPath.startsWith('/applications/') && cleanPath.endsWith('/withdraw') && method === 'POST') {
      const id = cleanPath.split('/')[2];
      const app = store.applications.find(a => a.id === id);
      if (!app) throw new ApiClientError(404, { error: 'Not Found', message: 'Application not found' });
      app.status = 'withdrawn';
      saveMockStore(store);
      return app as unknown as T;
    }

    if (cleanPath.startsWith('/applications/') && cleanPath.endsWith('/notes') && method === 'POST') {
      const id = cleanPath.split('/')[2];
      const user = getCurrentUser();
      const note = {
        id: 'nt_' + Math.random().toString(36).substr(2, 9),
        application_id: id,
        recruiter_id: user.id,
        content: options.body.content,
        is_private: !!options.body.is_private,
        created_at: new Date().toISOString()
      };
      store.recruiterNotes.push(note);
      saveMockStore(store);
      return note as unknown as T;
    }

    if (cleanPath.startsWith('/applications/') && cleanPath.endsWith('/notes') && method === 'GET') {
      const id = cleanPath.split('/')[2];
      const notes = store.recruiterNotes.filter(n => n.application_id === id);
      return notes as unknown as T;
    }

    if (cleanPath.startsWith('/applications/') && cleanPath.endsWith('/compute-match') && method === 'POST') {
      const id = cleanPath.split('/')[2];
      const ranking = store.rankings.find(r => r.application_id === id);
      if (!ranking) throw new ApiClientError(404, { error: 'Not Found', message: 'Ranking not found' });
      ranking.overall_score = Math.floor(Math.random() * 20) + 75;
      saveMockStore(store);
      return ranking as unknown as T;
    }

    // ─── Analytics ───
    if (cleanPath === '/analytics/recruiter/dashboard' && method === 'GET') {
      const user = getCurrentUser();
      const recruiterJobs = store.jobs.filter(j => j.recruiter_id === user.id);
      const totalJobs = recruiterJobs.length;
      
      const jobIds = recruiterJobs.map(j => j.id);
      const jobApps = store.applications.filter(a => jobIds.includes(a.job_id));
      const totalApps = jobApps.length;
      const shortlistedCount = jobApps.filter(a => a.status === 'shortlisted' || a.status === 'interview').length;
      
      const appRankings = store.rankings.filter(r => jobApps.map(a => a.id).includes(r.application_id));

      const byStatus: Record<string, number> = {};
      jobApps.forEach(a => {
        byStatus[a.status] = (byStatus[a.status] || 0) + 1;
      });

      const appsByJob = recruiterJobs.map(j => {
        return {
          title: j.title,
          count: store.applications.filter(a => a.job_id === j.id).length
        };
      });

      const recentApps = jobApps.slice(-5).map(app => {
        const cand = store.users.find(u => u.id === app.candidate_id);
        const job = store.jobs.find(j => j.id === app.job_id);
        const ranking = store.rankings.find(r => r.application_id === app.id);
        return {
          id: app.id,
          candidate_name: cand ? cand.full_name : 'Candidate',
          job_title: job ? job.title : 'Software Role',
          created_at: app.created_at,
          match_score: ranking ? ranking.overall_score : undefined,
          status: app.status
        };
      });

      return {
        total_applications: totalApps,
        total_jobs: totalJobs,
        applications_by_status: byStatus,
        applications_by_job: appsByJob,
        recent_applications: recentApps,
        top_skills: ['React', 'TypeScript', 'Python', 'FastAPI', 'Docker', 'SQL'],
        score_distribution: [
          { score: '60-70', count: appRankings.filter(r => r.overall_score >= 60 && r.overall_score < 70).length },
          { score: '70-80', count: appRankings.filter(r => r.overall_score >= 70 && r.overall_score < 80).length },
          { score: '80-90', count: appRankings.filter(r => r.overall_score >= 80 && r.overall_score < 90).length },
          { score: '90-100', count: appRankings.filter(r => r.overall_score >= 90).length }
        ],
        hiring_funnel: {
          applied: totalApps,
          reviewing: jobApps.filter(a => a.status === 'reviewing').length,
          shortlisted: shortlistedCount,
          interview: jobApps.filter(a => a.status === 'interview').length,
          offered: jobApps.filter(a => a.status === 'offered').length
        }
      } as unknown as T;
    }

    if (cleanPath === '/analytics/candidate/dashboard' && method === 'GET') {
      const user = getCurrentUser();
      const apps = store.applications.filter(a => a.candidate_id === user.id);
      
      const byStatus: Record<string, number> = {};
      apps.forEach(a => {
        byStatus[a.status] = (byStatus[a.status] || 0) + 1;
      });

      const appRankings = store.rankings.filter(r => apps.map(a => a.id).includes(r.application_id));
      const avgScore = appRankings.length > 0 ? (appRankings.reduce((sum, r) => sum + r.overall_score, 0) / appRankings.length) : 0;

      const recentApps = apps.slice(-5).map(app => {
        const job = store.jobs.find(j => j.id === app.job_id);
        const ranking = store.rankings.find(r => r.application_id === app.id);
        return {
          id: app.id,
          job_title: job ? job.title : 'Software Role',
          company_name: job ? job.company : 'Company',
          location: job ? job.location : 'Remote',
          created_at: app.created_at,
          match_score: ranking ? ranking.overall_score : undefined,
          status: app.status
        };
      });

      return {
        total_applications: apps.length,
        by_status: byStatus,
        avg_match_score: avgScore,
        recent_applications: recentApps
      } as unknown as T;
    }

    if (cleanPath.startsWith('/analytics/jobs/') && cleanPath.endsWith('/rankings') && method === 'GET') {
      const jobId = cleanPath.split('/')[3];
      const apps = store.applications.filter(a => a.job_id === jobId);
      
      const formatted = apps.map(app => {
        const cand = store.users.find(u => u.id === app.candidate_id);
        const ranking = store.rankings.find(r => r.application_id === app.id);
        return {
          ...(ranking || {
            overall_score: 0,
            semantic_score: 0,
            skill_score: 0,
            experience_score: 0,
            education_score: 0,
            is_shortlisted: false
          }),
          application: {
            ...app,
            candidate: cand ? { full_name: cand.full_name, email: cand.email } : { full_name: 'Candidate', email: 'email@candidate.com' }
          }
        };
      });

      formatted.sort((a, b) => b.overall_score - a.overall_score);
      formatted.forEach((r, idx) => {
        r.rank_position = idx + 1;
      });

      return {
        items: formatted,
        total: formatted.length,
        page: 1,
        size: 50,
        pages: 1
      } as unknown as T;
    }

    if (cleanPath.startsWith('/analytics/jobs/') && cleanPath.endsWith('/stats') && method === 'GET') {
      const jobId = cleanPath.split('/')[3];
      const apps = store.applications.filter(a => a.job_id === jobId);
      const total = apps.length;
      const shortlisted = apps.filter(a => a.status === 'shortlisted' || a.status === 'interview').length;
      
      const appRankings = store.rankings.filter(r => apps.map(a => a.id).includes(r.application_id));
      const avgScore = appRankings.length > 0 ? (appRankings.reduce((sum, r) => sum + r.overall_score, 0) / appRankings.length) : 0;

      const byStatus: Record<string, number> = {};
      apps.forEach(a => {
        byStatus[a.status] = (byStatus[a.status] || 0) + 1;
      });

      return {
        total,
        shortlisted,
        avg_score: avgScore,
        by_status: byStatus
      } as unknown as T;
    }

    // ─── Notifications ───
    if (cleanPath === '/notifications/' && method === 'GET') {
      const user = getCurrentUser();
      const list = store.notifications.filter(n => n.user_id === user.id);
      return list as unknown as T;
    }

    if (cleanPath === '/notifications/unread-count' && method === 'GET') {
      const user = getCurrentUser();
      const count = store.notifications.filter(n => n.user_id === user.id && !n.is_read).length;
      return { count } as unknown as T;
    }

    if (cleanPath.startsWith('/notifications/') && cleanPath.endsWith('/read') && method === 'PATCH') {
      const id = cleanPath.split('/')[2];
      const user = getCurrentUser();
      const notif = store.notifications.find(n => n.id === id && n.user_id === user.id);
      if (notif) notif.is_read = true;
      saveMockStore(store);
      return undefined as unknown as T;
    }

    if (cleanPath === '/notifications/mark-all-read' && method === 'POST') {
      const user = getCurrentUser();
      store.notifications.forEach(n => {
        if (n.user_id === user.id) n.is_read = true;
      });
      saveMockStore(store);
      return undefined as unknown as T;
    }

    throw new ApiClientError(404, { error: 'Not Found', message: `Route "${method} ${path}" not supported in Mock Mode` });
  }

  // ─── Authentication Endpoints ──────────────────────────────────────────────────
  auth = {
    register: (data: UserCreate): Promise<User> =>
      this.request<User>('POST', '/auth/register', { body: data }),

    login: async (data: LoginRequest): Promise<TokenResponse> => {
      const response = await this.request<TokenResponse>('POST', '/auth/login', { body: data });
      tokenStorage.setTokens(response.access_token, response.refresh_token);
      return response;
    },

    refresh: (refreshToken: string): Promise<TokenResponse> =>
      this.request<TokenResponse>('POST', '/auth/refresh', { body: { refresh_token: refreshToken } }),

    logout: (): Promise<{ message: string }> =>
      this.request<{ message: string }>('POST', '/auth/logout'),

    me: (): Promise<User> => this.request<User>('GET', '/auth/me', { requireAuth: true }),

    updateProfile: (data: UserUpdate): Promise<User> =>
      this.request<User>('PATCH', '/auth/me', { body: data, requireAuth: true }),
  };

  // ─── Resumes Endpoints ────────────────────────────────────────────────────────
  resumes = {
    upload: (file: File, setPrimary = true): Promise<ResumeDetail> => {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('set_as_primary', String(setPrimary));
      return this.request<ResumeDetail>('POST', '/resumes/', { formData });
    },

    list: (): Promise<Resume[]> => this.request<Resume[]>('GET', '/resumes/'),

    get: (id: string): Promise<ResumeDetail> =>
      this.request<ResumeDetail>('GET', `/resumes/${id}`),

    delete: (id: string): Promise<void> =>
      this.request<void>('DELETE', `/resumes/${id}`),

    setPrimary: (id: string): Promise<Resume> =>
      this.request<Resume>('PATCH', `/resumes/${id}/set-primary`),

    getAtsScore: (id: string): Promise<ATSScoreResponse> =>
      this.request<ATSScoreResponse>('GET', `/resumes/${id}/ats-score`),
  };

  // ─── Jobs Endpoints ───────────────────────────────────────────────────────────
  jobs = {
    create: (data: JobCreate): Promise<Job> =>
      this.request<Job>('POST', '/jobs/', { body: data }),

    list: (params?: {
      status?: string;
      search?: string;
      page?: number;
      size?: number;
    }): Promise<PaginatedResponse<Job>> =>
      this.request<PaginatedResponse<Job>>('GET', '/jobs/', { params }),

    get: (id: string): Promise<Job> => this.request<Job>('GET', `/jobs/${id}`),

    update: (id: string, data: JobUpdate): Promise<Job> =>
      this.request<Job>('PATCH', `/jobs/${id}`, { body: data }),

    delete: (id: string): Promise<void> =>
      this.request<void>('DELETE', `/jobs/${id}`),

    publish: (id: string): Promise<Job> =>
      this.request<Job>('POST', `/jobs/${id}/publish`),

    close: (id: string): Promise<Job> =>
      this.request<Job>('POST', `/jobs/${id}/close`),

    recomputeMatches: (id: string): Promise<{ message: string; count: number }> =>
      this.request('POST', `/jobs/${id}/recompute-matches`),
  };

  // ─── Applications Endpoints ────────────────────────────────────────────────────
  applications = {
    apply: (data: ApplicationCreate): Promise<Application> =>
      this.request<Application>('POST', '/applications/', { body: data }),

    myApplications: (params?: {
      status?: string;
      page?: number;
      size?: number;
    }): Promise<PaginatedResponse<Application>> =>
      this.request<PaginatedResponse<Application>>('GET', '/applications/my', { params }),

    getJobApplicants: (
      jobId: string,
      params?: { status?: string; page?: number; size?: number }
    ): Promise<PaginatedResponse<Application>> =>
      this.request<PaginatedResponse<Application>>('GET', `/applications/job/${jobId}`, { params }),

    get: (id: string): Promise<Application> =>
      this.request<Application>('GET', `/applications/${id}`),

    updateStatus: (id: string, status: string): Promise<Application> =>
      this.request<Application>('PATCH', `/applications/${id}/status`, { body: { status } }),

    withdraw: (id: string): Promise<Application> =>
      this.request<Application>('POST', `/applications/${id}/withdraw`),

    addNote: (
      id: string,
      data: { content: string; is_private?: boolean }
    ): Promise<RecruiterNote> =>
      this.request<RecruiterNote>('POST', `/applications/${id}/notes`, { body: data }),

    getNotes: (id: string): Promise<RecruiterNote[]> =>
      this.request<RecruiterNote[]>('GET', `/applications/${id}/notes`),

    computeMatch: (id: string): Promise<Ranking> =>
      this.request<Ranking>('POST', `/applications/${id}/compute-match`),
  };

  // ─── Analytics Endpoints ───────────────────────────────────────────────────────
  analytics = {
    recruiterDashboard: (): Promise<RecruiterDashboard> =>
      this.request<RecruiterDashboard>('GET', '/analytics/recruiter/dashboard'),

    candidateDashboard: (): Promise<CandidateDashboard> =>
      this.request<CandidateDashboard>('GET', '/analytics/candidate/dashboard'),

    jobRankings: (
      jobId: string,
      params?: { page?: number; size?: number; min_score?: number }
    ): Promise<PaginatedResponse<Ranking & { application: Application }>> =>
      this.request('GET', `/analytics/jobs/${jobId}/rankings`, { params }),

    jobStats: (jobId: string): Promise<{
      total: number;
      shortlisted: number;
      avg_score: number;
      by_status: Record<string, number>;
    }> => this.request('GET', `/analytics/jobs/${jobId}/stats`),
  };

  // ─── Notifications Endpoints ───────────────────────────────────────────────────
  notifications = {
    list: (): Promise<Notification[]> =>
      this.request<Notification[]>('GET', '/notifications/'),

    unreadCount: (): Promise<{ count: number }> =>
      this.request('GET', '/notifications/unread-count'),

    markRead: (id: string): Promise<void> =>
      this.request<void>('PATCH', `/notifications/${id}/read`),

    markAllRead: (): Promise<void> =>
      this.request<void>('POST', '/notifications/mark-all-read'),
  };
}

// ─── Error Class ──────────────────────────────────────────────────────────────
export class ApiClientError extends Error {
  status: number;
  data: ApiError;

  constructor(status: number, data: ApiError) {
    super(data.message || data.error || 'API Error');
    this.status = status;
    this.data = data;
  }

  get isUnauthorized() {
    return this.status === 401;
  }

  get isForbidden() {
    return this.status === 403;
  }

  get isNotFound() {
    return this.status === 404;
  }

  get isConflict() {
    return this.status === 409;
  }

  get isValidationError() {
    return this.status === 422;
  }
}

// ─── Singleton export ─────────────────────────────────────────────────────────
export const apiClient = new ApiClient(API_BASE);
export default apiClient;
