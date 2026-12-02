import React, { useEffect, useState } from 'react';
import ReactDOM from 'react-dom/client';
import './styles.css';
import type { AgentMessageRecord, ApprovalRecord, AutonomousAgentRecord, ExecutionEventRecord, TaskRecord, ToolExecutionRecord, ToolRecord } from './desktop.d';

const navigation = ['Overview', 'AI Workspace', 'Tasks', 'Agents', 'Models', 'Providers', 'Tools', 'Projects', 'Files', 'Activity', 'Analytics', 'Settings'];

function App() {
  const [active, setActive] = useState('Overview');
  const [health, setHealth] = useState<'checking' | 'online' | 'offline'>('checking');
  const [tasks, setTasks] = useState<TaskRecord[]>([]);
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [events, setEvents] = useState<ExecutionEventRecord[]>([]);
  const [objective, setObjective] = useState('');
  const [tools, setTools] = useState<ToolRecord[]>([]);
  const [toolExecutions, setToolExecutions] = useState<ToolExecutionRecord[]>([]);
  const [autonomousAgents, setAutonomousAgents] = useState<AutonomousAgentRecord[]>([]);
  const [agentMessages, setAgentMessages] = useState<AgentMessageRecord[]>([]);
  const [approvals, setApprovals] = useState<ApprovalRecord[]>([]);
  const [masterState, setMasterState] = useState('ANALYZING');

  const loadTasks = async () => {
    const response = await fetch('http://127.0.0.1:8000/api/tasks');
    if (!response.ok) return;
    const data = await response.json() as TaskRecord[];
    setTasks(data);
  };

  const createTask = async () => {
    if (objective.trim().length < 3) return;
    const response = await fetch('http://127.0.0.1:8000/api/tasks', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ objective: objective.trim(), priority: 'normal' }),
    });
    if (!response.ok) return;
    const task = await response.json() as TaskRecord;
    setObjective('');
    setSelectedTaskId(task.id);
    await loadTasks();
  };

  const loadAutonomousState = async () => {
    const [agentsResponse, messagesResponse, approvalsResponse] = await Promise.all([
      fetch('http://127.0.0.1:8000/api/autonomy/agents'),
      fetch('http://127.0.0.1:8000/api/autonomy/messages'),
      fetch('http://127.0.0.1:8000/api/autonomy/approvals'),
    ]);
    if (agentsResponse.ok) setAutonomousAgents(await agentsResponse.json() as AutonomousAgentRecord[]);
    if (messagesResponse.ok) setAgentMessages(await messagesResponse.json() as AgentMessageRecord[]);
    if (approvalsResponse.ok) setApprovals(await approvalsResponse.json() as ApprovalRecord[]);
  };

  const submitAutonomousGoal = async () => {
    if (objective.trim().length < 3) return;
    const response = await fetch('http://127.0.0.1:8000/api/autonomy/goals', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ objective: objective.trim(), priority: 'normal' }),
    });
    if (!response.ok) return;
    const payload = await response.json() as { task_id: string; master_state: string };
    setMasterState(payload.master_state);
    setSelectedTaskId(payload.task_id);
    setObjective('');
    await loadTasks();
    await loadAutonomousState();
  };

  const executeAutonomousGoal = async (taskId: string) => {
    const response = await fetch(`http://127.0.0.1:8000/api/autonomy/goals/${taskId}/execute`, { method: 'POST' });
    if (!response.ok) return;
    const payload = await response.json() as { master_state: string };
    setMasterState(payload.master_state);
    await loadTasks();
    await loadAutonomousState();
  };

  const resolveApproval = async (approvalId: string, action: 'approve' | 'reject') => {
    await fetch(`http://127.0.0.1:8000/api/autonomy/approvals/${approvalId}/${action}`, { method: 'POST' });
    await loadAutonomousState();
  };

  const loadTools = async () => {
    const [toolResponse, executionResponse] = await Promise.all([
      fetch('http://127.0.0.1:8000/api/tools'),
      fetch('http://127.0.0.1:8000/api/tools/executions'),
    ]);
    if (toolResponse.ok) setTools(await toolResponse.json() as ToolRecord[]);
    if (executionResponse.ok) setToolExecutions(await executionResponse.json() as ToolExecutionRecord[]);
  };

  const executeTask = async (taskId: string) => {
    await fetch(`http://127.0.0.1:8000/api/tasks/${taskId}/execute`, { method: 'POST' });
    await loadTasks();
  };

  useEffect(() => {
    let mounted = true;
    window.desktop?.getBackendHealth().then((result) => {
      if (mounted) setHealth(result.ok ? 'online' : 'offline');
    });
    if (mounted) {
      void loadTasks();
      void loadTools();
    }
    return () => { mounted = false; };
  }, []);

  useEffect(() => {
    if (!selectedTaskId) {
      setEvents([]);
      return;
    }
    const source = new EventSource(`http://127.0.0.1:8000/api/tasks/${selectedTaskId}/events`);
    source.onmessage = (message) => {
      const event = JSON.parse(message.data) as ExecutionEventRecord;
      setEvents((current) => [...current.filter((item) => item.id !== event.id), event]);
      void loadTasks();
      void loadTools();
      void loadAutonomousState();
    };
    return () => source.close();
  }, [selectedTaskId]);

  const selectedTask = tasks.find((task) => task.id === selectedTaskId) ?? null;

  return (
    <main className="app">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark" /> Autonomous</div>
        <nav className="nav" aria-label="Main navigation">
          {navigation.map((item) => (
            <button key={item} className={active === item ? 'active' : ''} onClick={() => setActive(item)}>
              {item}
            </button>
          ))}
        </nav>
      </aside>
      <section className="content">
        <header className="topbar">
          <h1>{active}</h1>
          <span className={`health ${health === 'online' ? 'online' : ''}`}>
            Backend: {health}
          </span>
        </header>
        {active === 'Tasks' ? (
          <section className="task-workspace">
            <div className="task-composer">
              <input value={objective} onChange={(event) => setObjective(event.target.value)} placeholder="Describe a complex objective" />
              <button onClick={() => void createTask()} disabled={objective.trim().length < 3}>Create plan</button>
            </div>
            <div className="task-layout">
              <aside className="task-list">
                {tasks.map((task) => (
                  <button key={task.id} className={selectedTaskId === task.id ? 'selected' : ''} onClick={() => setSelectedTaskId(task.id)}>
                    <strong>{task.objective}</strong>
                    <span>{task.status}</span>
                  </button>
                ))}
              </aside>
              {selectedTask ? (
                <div className="task-detail">
                  <div className="task-heading">
                    <div><span className="eyebrow">Objective</span><h2>{selectedTask.objective}</h2></div>
                    {!['COMPLETED', 'FAILED', 'CANCELLED'].includes(selectedTask.status) ? (
                      <button onClick={() => void executeTask(selectedTask.id)}>Execute</button>
                    ) : null}
                  </div>
                  <div className="subtask-list">
                    {selectedTask.plan.subtasks.map((subtask) => (
                      <article className="subtask" key={subtask.id}>
                        <div><strong>{subtask.objective}</strong><span>{subtask.status}</span></div>
                        <p>{subtask.description}</p>
                        <small>Agent: {subtask.assigned_agent ?? 'unassigned'} · Model: {subtask.selected_model ?? 'none'} · Retries: {subtask.retry_count}</small>
                        {subtask.error ? <p className="error">{subtask.error}</p> : null}
                      </article>
                    ))}
                  </div>
                  <h3>Live events</h3>
                  <div className="event-list">
                    {events.map((event) => <p key={event.id}><time>{new Date(event.created_at).toLocaleTimeString()}</time> {event.message}</p>)}
                  </div>
                  {selectedTask.final_result ? <pre className="final-result">{JSON.stringify(selectedTask.final_result, null, 2)}</pre> : null}
                </div>
              ) : <div className="empty-state">Select or create a task to inspect its execution plan.</div>}
            </div>
          </section>
        ) : active === 'Tools' ? (
          <section className="tools-workspace">
            <div className="tool-grid">
              {tools.map((tool) => (
                <article className="tool-card" key={tool.id}>
                  <div><strong>{tool.name}</strong><span className="tool-risk">{tool.risk_level}</span></div>
                  <p>{tool.description}</p>
                  <small>Environment: {tool.environment} · Timeout: {tool.timeout_seconds}s</small>
                  <small>Permissions: {tool.required_permissions.join(', ')}</small>
                </article>
              ))}
            </div>
            <h3>Recent executions</h3>
            <div className="execution-list">
              {toolExecutions.map((execution) => (
                <article className="execution" key={execution.id}>
                  <div><strong>{execution.tool_id}</strong><span className={`execution-${execution.status.toLowerCase()}`}>{execution.status}</span></div>
                  <small>Agent: {execution.agent_id} · Duration: {execution.duration_ms ?? 0}ms · Environment: {execution.environment}</small>
                  {execution.error ? <p className="error">{execution.error}</p> : null}
                  {execution.output ? <pre>{JSON.stringify(execution.output, null, 2)}</pre> : null}
                </article>
              ))}
              {toolExecutions.length === 0 ? <p className="empty-state">No tool executions recorded.</p> : null}
            </div>
          </section>
        ) : active === 'AI Workspace' ? (
          <section className="autonomous-workspace">
            <div className="goal-composer">
              <div><span className="eyebrow">Master Agent</span><strong>{masterState}</strong></div>
              <input value={objective} onChange={(event) => setObjective(event.target.value)} placeholder="Enter a high-level autonomous goal" />
              <button onClick={() => void submitAutonomousGoal()} disabled={objective.trim().length < 3}>Start</button>
              {selectedTask ? <button onClick={() => void executeAutonomousGoal(selectedTask.id)}>Execute</button> : null}
            </div>
            <div className="autonomous-layout">
              <div className="execution-graph">
                <h3>Execution graph</h3>
                {selectedTask ? selectedTask.plan.subtasks.map((subtask) => (
                  <article className="graph-node" key={subtask.id}>
                    <strong>{subtask.title ?? subtask.objective}</strong>
                    <span>{subtask.status}</span>
                    <small>{subtask.assigned_agent ?? 'unassigned'} · retries {subtask.retry_count}</small>
                  </article>
                )) : <p className="empty-state">Submit a goal to create an execution graph.</p>}
              </div>
              <div className="agent-monitor">
                <h3>Agent monitor</h3>
                {autonomousAgents.map((agent) => (
                  <article className="agent-row" key={agent.id}>
                    <strong>{agent.name}</strong><small>{agent.role}</small>
                    <span>{agent.supported_tools.join(', ')}</span>
                  </article>
                ))}
              </div>
              <div className="timeline">
                <h3>Execution timeline</h3>
                {[...events.map((event) => ({ id: event.id, time: event.created_at, text: event.message })), ...agentMessages.map((message) => ({ id: message.message_id, time: message.timestamp, text: `${message.sender_agent} → ${message.recipient_agent}: ${message.message_type}` }))]
                  .sort((a, b) => a.time.localeCompare(b.time)).map((item) => <p key={item.id}><time>{new Date(item.time).toLocaleTimeString()}</time>{item.text}</p>)}
              </div>
              <div className="approval-center">
                <h3>Approval center</h3>
                {approvals.filter((approval) => approval.status === 'PENDING').map((approval) => (
                  <article className="approval" key={approval.id}>
                    <strong>{approval.operation}</strong><p>{approval.description}</p>
                    <small>{approval.requested_permissions.join(', ')}</small>
                    <button onClick={() => void resolveApproval(approval.id, 'approve')}>Approve</button>
                    <button onClick={() => void resolveApproval(approval.id, 'reject')}>Reject</button>
                  </article>
                ))}
                {approvals.filter((approval) => approval.status === 'PENDING').length === 0 ? <p className="empty-state">No pending approvals.</p> : null}
              </div>
            </div>
            {selectedTask?.final_result ? <pre className="final-result">{JSON.stringify(selectedTask.final_result, null, 2)}</pre> : null}
          </section>
        ) : (
          <div className="grid">
            <article className="card hero">
              <p style={{ color: '#7dd3fc', letterSpacing: '0.18em', textTransform: 'uppercase', fontSize: 12 }}>Command center</p>
              <h1>One objective. A coordinated workforce.</h1>
              <p>Phase 4 master orchestrator foundation.</p>
            </article>
            <article className="card"><h2>Active tasks</h2><strong>{tasks.filter((task) => ['PLANNED', 'QUEUED', 'RUNNING'].includes(task.status)).length}</strong></article>
            <article className="card"><h2>Running agents</h2><strong>{tasks.filter((task) => task.status === 'RUNNING').length}</strong></article>
            <article className="card"><h2>Recent artifacts</h2><strong>{tasks.filter((task) => task.final_result).length}</strong></article>
          </div>
        )}
      </section>
    </main>
  );
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
