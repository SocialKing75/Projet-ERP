// Types pour les workflows

export type StepStatus = "pending" | "running" | "done" | "failed" | "waiting";
export type WorkflowStatus = "running" | "waiting_kizeo" | "done" | "failed" | "cancelled";

export interface StepDetail {
  status: StepStatus;
  started_at?: string;
  finished_at?: string;
  error?: string;
  summary?: string;
}

export interface Workflow {
  item_id: string;
  board_id: string;
  status: WorkflowStatus;
  started_at?: string;
  finished_at?: string;
  current_step?: string;
  error?: string;
  steps: Record<string, StepDetail>;
}

export interface WorkflowListItem {
  item_id: string;
  board_id: string;
  status: WorkflowStatus;
  started_at?: string;
  finished_at?: string;
  current_step?: string;
  error?: string;
  progress: number;
  item_name?: string;
}

export interface WorkflowListResponse {
  items: WorkflowListItem[];
  total: number;
  page: number;
  page_size: number;
  has_more: boolean;
}

export interface WorkflowStats {
  total: number;
  running: number;
  waiting: number;
  done: number;
  failed: number;
  success_rate: number;
  avg_duration_seconds?: number;
}

// Types pour l'authentification

export interface LoginRequest {
  username: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface UserInfo {
  username: string;
  role: string;
}

// Types pour les services

export interface ServiceStatus {
  name: string;
  connected: boolean;
  message?: string;
  last_check?: string;
}

export interface ServicesStatus {
  monday: ServiceStatus;
  kizeo: ServiceStatus;
  yousign: ServiceStatus;
  dropbox: ServiceStatus;
  fidealis: ServiceStatus;
  qrcode: ServiceStatus;
}

export interface ServiceTestResponse {
  success: boolean;
  message: string;
  details?: Record<string, unknown>;
  duration_ms?: number;
}

// Types pour les projets

export interface ProjectStatus {
  key: string;
  label: string;
  active: boolean;
  can_launch: boolean;
  launched: boolean;
  launched_at?: string;
  reason?: string;
}

export interface ProjectsStatusResponse {
  projects: ProjectStatus[];
  total: number;
}

export interface ProjectLaunchResponse {
  success: boolean;
  project: ProjectStatus;
}

// Types pour les settings

export interface SettingsPublic {
  monday_board_id: string;
  monday_files_column_id: string;
  monday_status_column_id: string;
  monday_status_done_value: string;
  kizeo_form_id: string;
  kizeo_export_id: string;
  kizeo_export_name: string;
  kizeo_guard_field: string;
  yousign_env: string;
  signature_page: number;
  signature_x: number;
  signature_y: number;
  signature_width: number;
  signature_height: number;
  dropbox_upload_folder: string;
  dropbox_qrcode_folder: string;
  smtp_host: string;
  smtp_port: number;
  notify_recipients: string;
  host: string;
  port: number;
  log_level: string;
}

// Constantes

export const STEP_KEYS = [
  "fetch_monday_item",
  "open_kizeo",
  "export_kizeo_pdf",
  "generate_qrcodes",
  "insert_fidealis_url",
  "yousign_seal",
  "upload_signed_pdf",
  "update_qrcodes",
  "notify",
] as const;

export const STEP_LABELS: Record<string, string> = {
  fetch_monday_item: "Monday",
  open_kizeo: "Kizeo",
  export_kizeo_pdf: "PDF",
  generate_qrcodes: "QR Codes",
  insert_fidealis_url: "Fidealis",
  yousign_seal: "YouSign",
  upload_signed_pdf: "Upload",
  update_qrcodes: "MAJ QR",
  notify: "Notifier",
};

export const STEP_ICONS: Record<StepStatus, string> = {
  pending: "circle",
  running: "loader",
  done: "check-circle",
  failed: "x-circle",
  waiting: "clock",
};
