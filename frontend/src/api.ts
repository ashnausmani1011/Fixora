const configuredApiUrl = import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') || ''
const configuredLoopback = /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/i.test(configuredApiUrl)
const API_BASE_URL = import.meta.env.DEV && (!configuredApiUrl || configuredLoopback)
  ? '/api'
  : configuredApiUrl
let apiCompatibilityPromise: Promise<void> | null = null

function ensureApiCompatibility(): Promise<void> {
  if (!apiCompatibilityPromise) {
    apiCompatibilityPromise = (async () => {
      let health: Response
      try {
        health = await fetch(`${API_BASE_URL}/health`, { method: 'GET' })
      } catch {
        throw new Error('Fixora API is unreachable. Keep the backend running and check the app network.')
      }

      if (!health.ok) {
        throw new Error(`Fixora API health check failed (${health.status}).`)
      }

      const healthInfo = await health.json().catch(() => null)
      const compatible = healthInfo?.service === 'Fixora API'
        && healthInfo?.capabilities?.includes('admin-setup-v1')

      if (!compatible) {
        throw new Error('The API at this address is not the current Fixora backend.')
      }
    })().catch((error) => {
      apiCompatibilityPromise = null
      throw error
    })
  }

  return apiCompatibilityPromise
}

export function warmupFixoraApi(): Promise<void> {
  return ensureApiCompatibility()
}

async function fetchFromFixora(
  path: string,
  options: RequestInit,
): Promise<Response> {
  await ensureApiCompatibility()

  try {
    return await fetch(`${API_BASE_URL}${path}`, options)
  } catch {
    throw new Error('The connection to Fixora was interrupted. Check the network and retry.')
  }
}
export type UserRole = 'customer' | 'provider' | 'admin'
export type PreferredLanguage = 'en' | 'hi' | 'mr' | 'ur' | 'hl'

export interface User {
  id: string
  name: string
  email: string
  role: UserRole
  preferred_language: PreferredLanguage
  created_at: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}

export interface RegisterData {
  name: string
  email: string
  password: string
  role: 'customer' | 'provider' | 'admin'
  preferred_language: PreferredLanguage
  admin_setup_code?: string
}

export interface UserUpdateData {
  name?: string
  preferred_language?: PreferredLanguage
}

const TOKEN_KEY = 'fixora_access_token'

function getToken(): string | null {
  return sessionStorage.getItem(TOKEN_KEY)
}

async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const token = getToken()

  const headers = new Headers(options.headers)
  headers.set('Accept', 'application/json')

  if (options.body && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }

  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const response = await fetchFromFixora(path, {
    ...options,
    headers,
  })

  const data = await response.json().catch(() => null)

  if (!response.ok) {
    const detail = data?.detail

    const message = Array.isArray(detail)
      ? detail
          .map((item: { msg?: string }) => item.msg || 'Invalid input')
          .join(', ')
      : typeof detail === 'string'
        ? detail
        : `Request failed (${response.status})`

    throw new Error(message)
  }

  return data as T
}

export const authApi = {
  async login(email: string, password: string, persistSession = true): Promise<AuthResponse> {
    const result = await apiRequest<AuthResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })

    if (persistSession) sessionStorage.setItem(TOKEN_KEY, result.access_token)
    return result
  },

  completeLogin(accessToken: string): void {
    sessionStorage.setItem(TOKEN_KEY, accessToken)
  },

  register(data: RegisterData): Promise<User> {
    return apiRequest<User>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },

  me(): Promise<User> {
    return apiRequest<User>('/users/me')
  },

  updateProfile(data: UserUpdateData): Promise<User> {
    return apiRequest<User>('/users/me', {
      method: 'PATCH',
      body: JSON.stringify(data),
    })
  },

  logout(): void {
    sessionStorage.removeItem(TOKEN_KEY)
  },

  hasSession(): boolean {
    return Boolean(getToken())
  },
}

export type AssistantIntent =
  | 'create_task'
  | 'ask_services'
  | 'ask_how_it_works'
  | 'cancel_or_modify_booking'
  | 'general_conversation'
  | 'unknown'

export interface ExtractedTaskDetails {
  category_name: string | null
  pickup_locality: string | null
  dropoff_locality: string | null
  requested_date: string | null
  window_start_time: string | null
  window_end_time: string | null
  duration_min: number | null
  special_requirements: Record<string, unknown>
}

export interface AssistantExtractResponse {
  language: PreferredLanguage
  intent: AssistantIntent
  category_id: string | null
  extracted_details: ExtractedTaskDetails
  missing_fields: string[]
  clarification_question: string | null
  ready_for_task_creation: boolean
  used_fallback: boolean
  conversation_id: string | null
}

export interface AssistantExtractRequest {
  message: string
  language: PreferredLanguage
  conversation_id?: string | null
}

export interface AssistantTask {
  id: string
  customer_id: string
  category_id: string
  raw_text: string
  language: string
  pickup_locality: string
  pickup_lat: number
  pickup_lng: number
  dropoff_locality: string | null
  dropoff_lat: number | null
  dropoff_lng: number | null
  window_start: string
  window_end: string
  duration_min: number
  special_requirements: Record<string, unknown>
  status: string
  is_synthetic: boolean
  created_at: string
}

export interface AssistantTaskCreateRequest extends AssistantExtractRequest {
  pickup_locality?: string | null
  pickup_lat: number
  pickup_lng: number
  dropoff_locality?: string | null
  dropoff_lat?: number | null
  dropoff_lng?: number | null
  requested_date?: string | null;
  window_start_time?: string | null;
  window_end_time?: string | null;
}

export interface AssistantTaskCreateResponse {
  extraction: AssistantExtractResponse
  task: AssistantTask | null
  start_work_code?: string | null
  handoff_code?: string | null
}

export const assistantApi = {
  extract(data: AssistantExtractRequest): Promise<AssistantExtractResponse> {
    return apiRequest<AssistantExtractResponse>('/assistant/extract', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },

  createTask(
    data: AssistantTaskCreateRequest,
  ): Promise<AssistantTaskCreateResponse> {
    return apiRequest<AssistantTaskCreateResponse>('/assistant/tasks', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },
}

export interface PhotoDiagnosis {
  diagnosis: string
  suggested_service: string
  confidence: 'low' | 'medium' | 'high' | string
  urgency: 'routine' | 'urgent' | string
  safety_note: string
  cost_estimate: CostEstimate
  estimated_time: { min_minutes: number; max_minutes: number }
  image_saved: false
}

export interface CostEstimate {
  currency: 'INR' | string
  estimated_min: number
  estimated_max: number
  actual_total: number | null
  status: string
}

export const photoDiagnosisApi = {
  diagnose(photo: File, serviceHint: string, language: PreferredLanguage): Promise<PhotoDiagnosis> {
    const form = new FormData()
    form.append('photo', photo)
    form.append('service_hint', serviceHint)
    form.append('language', language)
    return apiRequest<PhotoDiagnosis>('/assistant/diagnose-photo', {
      method: 'POST',
      body: form,
    })
  },
}

export interface ProviderBooking {
  booking_id: string
  task_id: string
  status: string
  scheduled_start: string
  scheduled_end: string
  match_score: number
  explanation: Record<string, unknown>
  customer_id: string
  customer_name: string
  task_description: string
  category_name: string
  pickup_locality: string
  dropoff_locality: string | null
  duration_min: number
  task_status: string
  cost_tracking?: CostEstimate
}

export interface CustomerBooking {
  booking_id: string
  task_id: string
  status: string
  scheduled_start: string
  scheduled_end: string
  category_name: string
  task_description: string
  pickup_locality: string
  pickup_lat: number
  pickup_lng: number
  cost_tracking: CostEstimate
  provider_id: string
  provider_name: string
  provider_rating: number | null
  distance_km: number | null
  match_score: number
  // FIX: OTP ke liye - backend kisi bhi naam se bheje, sab cover kiya
  start_code?: string | null
  startCode?: string | null
  start_otp?: string | null
  otp?: string | null
  start_work_code?: string | null
}

export interface BookingLocation {
  booking_id: string
  status: string
  latitude: number | null
  longitude: number | null
  recorded_at: string | null
}

export interface BookingResponse {
  booking_id: string
  status: string
  provider_id: string
  scheduled_start: string
  scheduled_end: string
}

export interface BookingStatus {
  booking_id: string
  status: string
  provider_id: string
  scheduled_start: string
  scheduled_end: string
  events: Array<{
    event_type: string
    actor_user_id: string | null
    occurred_at: string
  }>
}

export type BookingLifecycleStatus = 'on_the_way' | 'arrived' | 'in_progress' | 'completed'

export interface LifecycleUpdate {
  startCode?: string
  handoffCode?: string
  actualCost?: number
}

export const bookingApi = {
  getMyBookings(): Promise<ProviderBooking[]> {
    return apiRequest<ProviderBooking[]>('/bookings/my')
  },

  getMyCustomerBookings(): Promise<CustomerBooking[]> {
    return apiRequest<CustomerBooking[]>('/bookings/customer/my')
  },

  getBookingStatus(bookingId: string): Promise<BookingStatus> {
    return apiRequest<BookingStatus>(`/bookings/${bookingId}/status`)
  },

  selectProvider(bookingId: string): Promise<BookingResponse> {
    return apiRequest<BookingResponse>(
      `/bookings/customer/${bookingId}/select-provider`,
      { method: 'POST' },
    )
  },

  respond(
    bookingId: string,
    decision: 'accepted' | 'declined',
  ): Promise<BookingResponse> {
    return apiRequest<BookingResponse>(
      `/bookings/${bookingId}/respond`,
      {
        method: 'POST',
        body: JSON.stringify({ decision }),
      },
    )
  },

  updateLifecycle(
    bookingId: string,
    status: BookingLifecycleStatus,
    update: LifecycleUpdate = {},
  ): Promise<BookingResponse> {
    return apiRequest<BookingResponse>(
      `/bookings/${bookingId}/lifecycle`,
      {
        method: 'POST',
        body: JSON.stringify({
          status,
          start_code: update.startCode,
          handoff_code: update.handoffCode,
          actual_cost: update.actualCost,
        }),
      },
    )
  },
}

export const trackingApi = {
  updateLocation(
    bookingId: string,
    latitude: number,
    longitude: number,
  ): Promise<BookingLocation> {
    return apiRequest<BookingLocation>(`/bookings/${bookingId}/location`, {
      method: 'POST',
      body: JSON.stringify({ latitude, longitude }),
    })
  },

  getLatestLocation(bookingId: string): Promise<BookingLocation> {
    return apiRequest<BookingLocation>(`/bookings/${bookingId}/location`)
  },
}

export interface CustomerTask {
  id: string
  customer_id: string
  category_id: string
  raw_text: string
  language: string
  pickup_locality: string
  pickup_lat: number
  pickup_lng: number
  dropoff_locality: string | null
  dropoff_lat: number | null
  dropoff_lng: number | null
  window_start: string
  window_end: string
  duration_min: number
  special_requirements: Record<string, unknown>
  status: string
  is_synthetic: boolean
  created_at: string
}

export const taskApi = {
  getMyTasks(): Promise<CustomerTask[]> {
    return apiRequest<CustomerTask[]>('/tasks/my')
  },
}

export interface MatchingRunRequest {
  planning_date: string
  local_search_seconds: number
}

export interface MatchingAssignment {
  task_id: string
  provider_id: string
  scheduled_start_minute: number
  static_fit: number
  inbound_travel_minutes: number
  service_minutes: number
}

export interface MatchingRunResponse {
  run_id: string
  algorithm_name: string
  planning_date: string
  runtime_ms: number
  metrics: {
    total_tasks: number
    assigned_tasks: number
    unassigned_tasks: number
    assignment_rate: number
    total_travel_minutes: number
    total_mismatch: number
    workload_imbalance: number
    local_search_iterations: number
  }
  booking_count: number
}

export interface MatchingRunDetails extends MatchingRunResponse {
  feature: string
  algorithm_version: string
  parameters: Record<string, unknown>
  input_summary: {
    planning_date: string
    total_tasks: number
    total_providers: number
  }
  result: {
    assignments: MatchingAssignment[]
    unassigned_task_ids: string[]
    objective: Record<string, number>
    local_search_iterations: number
  }
  data_source: string
  created_at: string
}

export const matchingApi = {
  run(data: MatchingRunRequest): Promise<MatchingRunResponse> {
    return apiRequest<MatchingRunResponse>('/matching/run', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },

  getRun(runId: string): Promise<MatchingRunDetails> {
    return apiRequest<MatchingRunDetails>(`/matching/runs/${runId}`)
  },
}

export interface ProviderAvailability {
  provider_id: string
  weekday: number
  start_time: string
  end_time: string
}

export interface ProviderAvailabilityUpdate {
  weekday: number
  start_time: string
  end_time: string
}

export interface ProviderProfile {
  user_id: string
  service_radius_km: number
  base_lat: number
  base_lng: number
  max_daily_minutes: number
  rating_sum: number
  rating_count: number
  verification_status: 'pending' | 'approved' | 'rejected'
}

export interface ProviderServiceCatalogItem {
  category_id: string
  name: string
  default_duration_min: number
}

export interface ProviderSkill {
  category_id: string
  experience_level: number
}

export const providerProfileApi = {
  getMine(): Promise<ProviderProfile> {
    return apiRequest<ProviderProfile>('/providers/me')
  },
}

export const providerSkillsApi = {
  getCatalog(): Promise<ProviderServiceCatalogItem[]> {
    return apiRequest<ProviderServiceCatalogItem[]>('/provider-skills/catalog')
  },
  getMine(): Promise<ProviderSkill[]> {
    return apiRequest<ProviderSkill[]>('/provider-skills/me')
  },
  add(category_id: string, experience_level: number): Promise<ProviderSkill> {
    return apiRequest<ProviderSkill>('/provider-skills', {
      method: 'POST',
      body: JSON.stringify({ category_id, experience_level }),
    })
  },
  remove(categoryId: string): Promise<void> {
    return apiRequest<void>(`/provider-skills/${categoryId}`, {
      method: 'DELETE',
    })
  },
}

export const availabilityApi = {
  getMyAvailability(): Promise<ProviderAvailability[]> {
    return apiRequest<ProviderAvailability[]>(
      '/providers/me/availability',
    )
  },

  updateMyAvailability(
    data: ProviderAvailabilityUpdate,
  ): Promise<ProviderAvailability> {
    return apiRequest<ProviderAvailability>(
      '/providers/me/availability',
      {
        method: 'PUT',
        body: JSON.stringify(data),
      },
    )
  },

  deleteMyAvailability(weekday: number): Promise<void> {
    return apiRequest<void>(
      `/providers/me/availability/${weekday}`,
      {
        method: 'DELETE',
      },
    )
  },
}

/* =========================================
   ADMIN API
========================================= */

export type ProviderVerificationStatus =
  | 'pending'
  | 'approved'
  | 'rejected'

export type TaskStatus =
  | 'pending_review'
  | 'pending'
  | 'matched'
  | 'completed'
  | 'rejected'

export type MatchingAlgorithm = 'F2' | 'F3'
export type MatchingDataSource = 'live' | 'synthetic'

export interface AdminDashboard {
  message: string
  admin: {
    user_id: string
    name: string
  }
  users: {
    total: number
    customers: number
    providers: number
  }
  providers: {
    total: number
    verification: Record<ProviderVerificationStatus, number>
  }
  tasks: {
    total: number
    status: Record<TaskStatus, number>
  }
  bookings: {
    total: number
  }
}

export interface AdminPaginationQuery {
  limit?: number
  offset?: number
}

export interface AdminUsersQuery extends AdminPaginationQuery {
  search?: string
  role?: UserRole
}

export interface AdminProvidersQuery extends AdminPaginationQuery {
  search?: string
  verification_status?: ProviderVerificationStatus
}

export interface AdminTasksQuery extends AdminPaginationQuery {
  search?: string
  status?: TaskStatus
}

export interface AdminMatchingRunsQuery extends AdminPaginationQuery {
  algorithm_name?: MatchingAlgorithm
  data_source?: MatchingDataSource
}

export interface AdminUser {
  id: string
  name: string
  email: string
  role: UserRole
  preferred_language: PreferredLanguage
  locality: string | null
  is_synthetic: boolean
  created_at: string
}

export interface AdminProvider {
  provider_id: string
  name: string
  email: string
  locality: string | null
  preferred_language: PreferredLanguage
  verification_status: ProviderVerificationStatus
  service_radius_km: number
  max_daily_minutes: number
  average_rating: number | null
  rating_count: number
  reviewed_by: string | null
  reviewed_at: string | null
  review_notes: string | null
  created_at: string
}

export interface AdminProviderReviewRequest {
  decision: 'approved' | 'rejected'
  review_notes?: string | null
}

export interface AdminProviderReviewResponse {
  provider_id: string
  verification_status: ProviderVerificationStatus
  reviewed_by: string
  reviewed_at: string
  review_notes: string | null
}

export interface AdminTask {
  task_id: string
  customer: {
    user_id: string
    name: string
    email: string
  }
  category: {
    category_id: string
    name: string
    requires_extra_review: boolean
  }
  description: string
  language: string
  pickup_locality: string
  dropoff_locality: string | null
  window_start: string
  window_end: string
  duration_min: number
  special_requirements: Record<string, unknown>
  status: TaskStatus
  is_synthetic: boolean
  provider_assignments: Array<{
    booking_id: string
    provider_id: string
    provider_name: string
    status: string
    match_score: number
    distance_km: number | null
  }>
  created_at: string
}

export interface AdminTaskReviewRequest {
  decision: 'approved' | 'rejected'
}

export interface AdminTaskReviewResponse {
  task_id: string
  status: TaskStatus
}

export interface AdminPaginatedUsers {
  total: number
  limit: number
  offset: number
  users: AdminUser[]
}

export interface AdminPaginatedProviders {
  total: number
  limit: number
  offset: number
  providers: AdminProvider[]
}

export interface AdminPaginatedTasks {
  total: number
  limit: number
  offset: number
  tasks: AdminTask[]
}

export interface AdminMatchingRun {
  run_id: string
  algorithm_name: MatchingAlgorithm
  algorithm_version: string
  planning_date: string | null
  total_tasks: number | null
  assigned_tasks: number | null
  unassigned_tasks: number | null
  assignment_rate: number | null
  runtime_ms: number
  metrics: Record<string, number | null>
  data_source: MatchingDataSource
  created_at: string
}

export interface AdminPaginatedMatchingRuns {
  total: number
  limit: number
  offset: number
  runs: AdminMatchingRun[]
}

export interface AdminAlgorithmSummary {
  runs: number
  total_tasks: number
  assigned_tasks: number
  unassigned_tasks: number
  assignment_rate: number
}

export interface AdminAnalytics {
  matching: {
    total_runs: number
    non_empty_runs: number
    empty_runs: number
    total_tasks_evaluated: number
    assigned_tasks: number
    unassigned_tasks: number
    overall_assignment_rate: number
    average_runtime_ms: number
    average_travel_minutes_per_non_empty_run: number
    algorithm_breakdown: Record<string, AdminAlgorithmSummary>
  }
}

function buildAdminQuery(params: object): string {
  const query = new URLSearchParams()

  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== '') {
      query.set(key, String(value))
    }
  })

  const queryString = query.toString()
  return queryString ? `?${queryString}` : ''
}

export const adminApi = {
  getDashboard(): Promise<AdminDashboard> {
    return apiRequest<AdminDashboard>('/admin/dashboard')
  },

  getUsers(
    params: AdminUsersQuery = {},
  ): Promise<AdminPaginatedUsers> {
    return apiRequest<AdminPaginatedUsers>(
      `/admin/users${buildAdminQuery(params)}`,
    )
  },

  getProviders(
    params: AdminProvidersQuery = {},
  ): Promise<AdminPaginatedProviders> {
    return apiRequest<AdminPaginatedProviders>(
      `/admin/providers${buildAdminQuery(params)}`,
    )
  },

  getTasks(
    params: AdminTasksQuery = {},
  ): Promise<AdminPaginatedTasks> {
    return apiRequest<AdminPaginatedTasks>(
      `/admin/tasks${buildAdminQuery(params)}`,
    )
  },

  getMatchingRuns(
    params: AdminMatchingRunsQuery = {},
  ): Promise<AdminPaginatedMatchingRuns> {
    return apiRequest<AdminPaginatedMatchingRuns>(
      `/admin/matching-runs${buildAdminQuery(params)}`,
    )
  },

   getAnalytics(): Promise<AdminAnalytics> {
    return apiRequest<AdminAnalytics>('/admin/analytics')
  },

  reviewProvider(
    providerId: string,
    request: AdminProviderReviewRequest,
  ): Promise<AdminProviderReviewResponse> {
    return apiRequest<AdminProviderReviewResponse>(
      `/admin/providers/${providerId}/review`,
      {
        method: 'POST',
        body: JSON.stringify(request),
      },
    )
  },
    reviewTask(
    taskId: string,
    request: AdminTaskReviewRequest,
  ): Promise<AdminTaskReviewResponse> {
    return apiRequest<AdminTaskReviewResponse>(
      `/admin/tasks/${taskId}/review`,
      {
        method: 'POST',
        body: JSON.stringify(request),
      },
    )
  },
}

// ===== PRICING API (append at bottom) =====

export interface PriceQuoteResponse {
  quote_id: string;
  task_id: string;
  category_name: string;
  base_min: number;
  base_max: number;
  discount_amount: number;
  emergency_surcharge: number;
  final_min: number;
  final_max: number;
  coupon_code: string | null;
  is_emergency: boolean;
  reason: string;
  expires_at: string;
}

export interface CouponListItem {
  code: string;
  kind: string;
  description: string;
  min_booking_value: number;
  percent_off: number;
  flat_off: number;
  max_discount_cap: number | null;
}

export const pricingApi = {
  createQuote: (task_id: string, coupon_code: string | null, is_emergency: boolean) =>
    apiRequest<PriceQuoteResponse>('/pricing/quote', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ task_id, coupon_code, is_emergency }),
    }),
  listCoupons: () => apiRequest<CouponListItem[]>('/pricing/coupons'),
};
// ===== PROVIDER SOS / ADMIN EMERGENCY ALERTS =====
export interface SOSAlert {
  id: string
  provider_id: string
  provider_name: string
  provider_email: string
  reason: string
  latitude: number | null
  longitude: number | null
  status: 'open' | 'acknowledged' | 'resolved'
  created_at: string | null
  acknowledged_at?: string | null
  resolved_at?: string | null
  acknowledged_by?: string | null
}

export const sosApi = {
  createAlert(payload: { reason: string; latitude?: number; longitude?: number }): Promise<SOSAlert> {
    return apiRequest<SOSAlert>('/sos/alerts', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  getAdminAlerts(): Promise<{ alerts: SOSAlert[] }> {
    return apiRequest<{ alerts: SOSAlert[] }>('/sos/admin/alerts')
  },
  updateAdminAlert(alertId: string, status: 'acknowledged' | 'resolved'): Promise<SOSAlert> {
    return apiRequest<SOSAlert>(`/sos/admin/alerts/${alertId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    })
  },
}


export interface BookingChatMessage {
  id: string
  booking_id: string
  sender_user_id: string
  sender_role: 'customer' | 'provider'
  message: string
  created_at: string | null
}

export const bookingChatApi = {
  getMessages(bookingId: string): Promise<BookingChatMessage[]> {
    return apiRequest<BookingChatMessage[]>(`/bookings/${bookingId}/chat`)
  },
  sendMessage(bookingId: string, message: string): Promise<BookingChatMessage> {
    return apiRequest<BookingChatMessage>(`/bookings/${bookingId}/chat`, {
      method: 'POST',
      body: JSON.stringify({ message }),
    })
  },
}

