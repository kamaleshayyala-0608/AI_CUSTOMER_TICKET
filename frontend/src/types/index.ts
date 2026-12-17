export type RoleName = "Administrator" | "Manager" | "Agent" | "Customer";

export interface User {
  id: string;
  email: string;
  full_name?: string;
  role?: Role;
  is_active: boolean;
  is_verified: boolean;
}

export interface Role {
  id: string;
  name: RoleName;
  description?: string;
}

export interface Customer {
  id: string;
  user_id?: string;
  name: string;
  email: string;
  phone?: string;
  account_status: string;
  created_at?: string;
  updated_at?: string;
}

export interface TicketCategory {
  id: string;
  name: string;
  description?: string;
  is_active: boolean;
}

export interface TicketPriority {
  id: string;
  name: string;
  level: number;
  description?: string;
  is_active: boolean;
}

export interface TicketStatus {
  id: string;
  name: string;
  description?: string;
  is_active: boolean;
}

export interface Ticket {
  id: string;
  ticket_number: string;
  customer_id: string;
  category_id?: string;
  priority_id?: string;
  status_id?: string;
  assigned_agent_id?: string;
  subject: string;
  description?: string;
  ai_summary?: string;
  suggested_category?: string;
  suggested_priority?: string;
  product_name?: string;
  product_id?: string;
  sla_status?: string;
  first_response_at?: string;
  resolved_at?: string;
  closed_at?: string;
  source: string;
  created_at?: string;
  updated_at?: string;
  category?: TicketCategory;
  priority?: TicketPriority;
  status?: TicketStatus;
  comments?: TicketComment[];
  attachments?: TicketAttachment[];
}

export interface TicketComment {
  id: string;
  ticket_id: string;
  author_id?: string;
  author_type: string;
  content: string;
  is_internal: boolean;
  created_at?: string;
}

export interface TicketAttachment {
  id: string;
  ticket_id: string;
  original_filename: string;
  mime_type?: string;
  file_size?: number;
  created_at?: string;
}

export interface KnowledgeDocument {
  id: string;
  title: string;
  content?: string;
  category?: string;
  document_type?: string;
  status: string;
  version: string;
  product_name?: string;
  product_id?: string;
  description?: string;
  processing_status?: string;
  processing_error?: string;
  original_filename?: string;
  file_path?: string;
  mime_type?: string;
  file_size?: number;
  internal?: boolean;
  created_by_id?: string;
  approved_by_id?: string;
  created_at?: string;
  updated_at?: string;
  approved_at?: string;
}

export interface KnowledgeSource {
  document_id: string;
  title: string;
  category?: string;
}

export interface AIConversation {
  id: string;
  customer_id: string;
  title?: string;
  status: string;
  escalated: boolean;
  ticket_id?: string;
  created_at?: string;
  updated_at?: string;
}

export interface AIMessage {
  id: string;
  conversation_id: string;
  role: string;
  content: string;
  sources: KnowledgeSource[];
  created_at?: string;
}

export interface AIFeedback {
  id: string;
  conversation_id: string;
  message_id?: string;
  customer_id: string;
  helpful: boolean;
  resolved?: boolean;
  comment?: string;
}

export interface Notification {
  id: string;
  type: string;
  title: string;
  content?: string;
  ticket_id?: string;
  is_read: boolean;
  read_at?: string;
  created_at?: string;
}

export interface AuditLog {
  id: string;
  user_id?: string;
  action: string;
  entity_type: string;
  entity_id?: string;
  metadata?: Record<string, any>;
  timestamp?: string;
}

export interface SLARule {
  id: string;
  priority_id: string;
  response_target_minutes: number;
  resolution_target_minutes: number;
  escalation_threshold_minutes?: number;
  is_active: boolean;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  loading: boolean;
  login: (token: string, user: User) => void;
  logout: () => void;
}

export interface DashboardMetrics {
  ticket_metrics: {
    total_tickets: number;
    open_tickets: number;
    pending_tickets: number;
    resolved_tickets: number;
    escalated_tickets: number;
    closed_tickets: number;
  };
  agent_metrics: any[];
  sla_metrics: any;
  ai_metrics: any;
}
