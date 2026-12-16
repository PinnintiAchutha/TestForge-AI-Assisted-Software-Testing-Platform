export interface Role {
  id: number
  name: string
  display_name: string
  description?: string
  permissions: { id: number; code: string; name: string; module: string }[]
}

export interface User {
  id: number
  email: string
  username: string
  full_name: string
  job_title?: string
  avatar_color: string
  is_active: boolean
  role: Role
  last_login_at?: string
  created_at: string
}

export interface Project {
  id: number
  name: string
  key: string
  description?: string
  status: string
  repository_path?: string
  base_url?: string
  config: Record<string, unknown>
  owner_id: number
  created_at: string
  updated_at: string
  member_count: number
  test_case_count: number
  open_bug_count: number
  pass_rate: number
}

export interface Requirement {
  id: number
  project_id: number
  title: string
  description: string
  module_name?: string
  category: string
  priority: string
  business_impact: number
  extracted_keywords: string[]
  created_at: string
}

export interface TestStep {
  id?: number
  step_number: number
  action: string
  test_data?: string
  expected_result: string
}

export interface TestCase {
  id: number
  project_id: number
  requirement_id?: number
  code: string
  title: string
  description?: string
  preconditions?: string
  expected_result: string
  category: string
  test_type: string
  priority: string
  severity: string
  status: string
  is_automated: boolean
  ai_generated: boolean
  quality_score: number
  priority_score: number
  tags: string[]
  version: number
  created_at: string
  updated_at: string
  steps: TestStep[]
}

export interface TestSuite {
  id: number
  project_id: number
  name: string
  description?: string
  suite_type: string
  test_case_ids: number[]
  test_case_count: number
  created_at: string
}

export interface TestScript {
  id: number
  project_id: number
  test_case_id?: number
  name: string
  framework: string
  file_path?: string
  script_content: string
  timeout_seconds: number
  is_validated: boolean
  validation_notes?: string
  created_at: string
}

export interface TestResult {
  id: number
  test_run_id: number
  test_case_id?: number
  test_script_id?: number
  test_name: string
  status: string
  duration_ms: number
  error_message?: string
  stack_trace?: string
  stdout?: string
  screenshot_path?: string
}

export interface TestRun {
  id: number
  project_id: number
  name: string
  trigger_type: string
  framework: string
  status: string
  parallel_workers: number
  timeout_seconds: number
  total_tests: number
  passed_tests: number
  failed_tests: number
  skipped_tests: number
  duration_seconds: number
  execution_log?: string
  created_at: string
  results: TestResult[]
}

export interface BugReport {
  id: number
  project_id: number
  bug_key: string
  title: string
  description: string
  steps_to_reproduce?: string
  environment?: string
  status: string
  severity: string
  priority: string
  category: string
  root_cause_suggestion?: string
  debugging_steps: string[]
  is_flaky_suspected: boolean
  duplicate_of_id?: number
  reporter_id?: number
  assignee_id?: number
  created_at: string
  comments: { id: number; author_name?: string; content: string; created_at: string }[]
  status_history: { id: number; old_status?: string; new_status: string; note?: string; created_at: string }[]
  attachments: { id: number; filename: string; content_type: string; file_size: number; created_at: string }[]
}

export interface APICollection {
  id: number
  project_id: number
  name: string
  description?: string
  base_url?: string
  default_headers: Record<string, string>
  request_count: number
}

export interface APIRequestItem {
  id: number
  collection_id: number
  name: string
  method: string
  url: string
  headers: Record<string, string>
  query_params: Record<string, unknown>
  body_json?: Record<string, unknown>
  expected_status: number
  max_response_time_ms: number
  response_schema?: Record<string, unknown>
}

export interface APIExecutionHistory {
  id: number
  api_request_id: number
  status_code?: number
  response_time_ms: number
  passed: boolean
  status_valid: boolean
  schema_valid: boolean
  response_time_valid: boolean
  response_body?: string
  validation_errors: string[]
  created_at: string
}

export interface CoverageReport {
  id: number
  project_id: number
  target_path: string
  line_coverage: number
  branch_coverage: number
  total_statements: number
  covered_statements: number
  missing_statements: number
  module_breakdown: {
    module: string
    statements: number
    covered_lines: number
    missing_lines: number
    line_coverage: number
    missing_line_numbers: number[]
  }[]
  uncovered_modules: string[]
  recommendations: string[]
  created_at: string
}

export interface NotificationItem {
  id: number
  category: string
  title: string
  message: string
  link?: string
  is_read: boolean
  created_at: string
}

export interface ReportItem {
  id: number
  project_id?: number
  title: string
  report_type: string
  report_format: string
  file_path?: string
  summary_data: Record<string, unknown>
  created_at: string
}
