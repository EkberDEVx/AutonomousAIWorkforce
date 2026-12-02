interface DesktopApi {
  getBackendHealth: () => Promise<{
    ok: boolean;
    data?: { status: string; phase: string };
    error?: string;
  }>;
}

declare global {
  interface Window {
    desktop?: DesktopApi;
  }
}

export interface TaskSubtask {
  id: string;
  title?: string;
  objective: string;
  description: string;
  required_capabilities: string[];
  assigned_agent: string | null;
  selected_model: string | null;
  dependencies: string[];
  status: string;
  retry_count: number;
  output: Record<string, unknown> | null;
  error: string | null;
}

export interface TaskPlan {
  subtasks: TaskSubtask[];
  estimated_complexity: string;
  rationale: string;
}

export interface TaskRecord {
  id: string;
  objective: string;
  priority: string;
  status: string;
  plan: TaskPlan;
  final_result: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface ToolRecord {
  id: string;
  name: string;
  description: string;
  version: string;
  required_permissions: string[];
  environment: string;
  timeout_seconds: number;
  risk_level: string;
}

export interface ToolExecutionRecord {
  id: string;
  task_id: string | null;
  agent_id: string;
  tool_id: string;
  status: string;
  input: Record<string, unknown>;
  output: Record<string, unknown> | null;
  error: string | null;
  environment: string;
  started_at: string;
  ended_at: string | null;
  duration_ms: number | null;
}

export interface AutonomousAgentRecord {
  id: string;
  name: string;
  role: string;
  capabilities: string[];
  supported_tools: string[];
  supported_task_types: string[];
}

export interface AgentMessageRecord {
  message_id: string;
  conversation_id: string;
  task_id: string | null;
  sender_agent: string;
  recipient_agent: string;
  message_type: string;
  payload: Record<string, unknown>;
  timestamp: string;
  correlation_id: string;
}

export interface ApprovalRecord {
  id: string;
  task_id: string;
  operation: string;
  description: string;
  requested_permissions: string[];
  status: string;
  requested_at: string;
  expires_at: string;
  resolved_at: string | null;
}

export interface ExecutionEventRecord {
  id: string;
  task_id: string;
  subtask_id: string | null;
  event_type: string;
  message: string;
  details: Record<string, unknown>;
  created_at: string;
}
