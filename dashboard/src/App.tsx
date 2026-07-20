import { useState, useEffect } from 'react';
import { api, Task, Approval } from './api';

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    IDLE: 'bg-gray-100 text-gray-800',
    PLANNING: 'bg-blue-100 text-blue-800',
    EXECUTING: 'bg-yellow-100 text-yellow-800',
    WAITING_HUMAN_APPROVAL: 'bg-orange-100 text-orange-800',
    COMPLETED: 'bg-green-100 text-green-800',
    FAILED: 'bg-red-100 text-red-800',
    CANCELLED: 'bg-gray-100 text-gray-500',
  };
  return (
    <span className={`px-2 py-1 rounded-full text-xs font-medium ${colors[status] || 'bg-gray-100'}`}>
      {status}
    </span>
  );
}

function TaskList({ tasks, onSelect }: { tasks: Task[]; onSelect: (id: string) => void }) {
  return (
    <div className="bg-white rounded-lg shadow p-4">
      <h2 className="text-lg font-semibold mb-3">Agent Tasks</h2>
      <div className="space-y-2">
        {tasks.map((t) => (
          <div key={t.task_id} onClick={() => onSelect(t.task_id)}
            className="p-3 border rounded-lg hover:bg-gray-50 cursor-pointer flex justify-between items-center">
            <div>
              <p className="font-medium text-sm">{t.task}</p>
              <p className="text-xs text-gray-500">{t.task_id.slice(0, 8)}</p>
            </div>
            <StatusBadge status={t.status} />
          </div>
        ))}
        {tasks.length === 0 && <p className="text-gray-500 text-sm">No tasks yet.</p>}
      </div>
    </div>
  );
}

function TaskDetail({ task, traces, onBack }: { task: Task; traces: any[]; onBack: () => void }) {
  return (
    <div className="bg-white rounded-lg shadow p-4">
      <button onClick={onBack} className="text-blue-600 text-sm mb-3">&larr; Back</button>
      <h2 className="text-lg font-semibold mb-2">{task.task}</h2>
      <StatusBadge status={task.status} />
      {task.result && <p className="mt-2 text-sm text-green-700">{task.result}</p>}
      {task.error && <p className="mt-2 text-sm text-red-700">{task.error}</p>}
      <h3 className="mt-4 font-medium text-sm">Execution Trace</h3>
      <div className="mt-2 space-y-1">
        {traces.map((tr) => (
          <div key={tr.event_id} className="flex items-center gap-2 text-xs">
            <span className={`w-2 h-2 rounded-full ${tr.success ? 'bg-green-500' : 'bg-red-500'}`} />
            <span className="font-mono">{tr.event}</span>
            {tr.tool && <span className="text-gray-500">({tr.tool})</span>}
            {tr.duration_ms && <span className="text-gray-400">{Math.round(tr.duration_ms)}ms</span>}
          </div>
        ))}
        {traces.length === 0 && <p className="text-gray-500 text-xs">No traces yet.</p>}
      </div>
    </div>
  );
}

function ApprovalCenter({ approvals, onApprove, onReject }: {
  approvals: Approval[]; onApprove: (id: string) => void; onReject: (id: string) => void;
}) {
  return (
    <div className="bg-white rounded-lg shadow p-4">
      <h2 className="text-lg font-semibold mb-3">Pending Approvals</h2>
      {approvals.length === 0 && <p className="text-gray-500 text-sm">No pending approvals.</p>}
      {approvals.map((a) => (
        <div key={a.task_id} className="p-3 border rounded-lg mb-2">
          <p className="font-medium text-sm">{a.action}</p>
          <div className="flex items-center gap-2 mt-1">
            <StatusBadge status={a.risk_level} />
            <span className="text-xs text-gray-500">{a.tool}</span>
          </div>
          <div className="mt-2 flex gap-2">
            <button onClick={() => onApprove(a.task_id)}
              className="px-3 py-1 bg-green-600 text-white text-xs rounded hover:bg-green-700">Approve</button>
            <button onClick={() => onReject(a.task_id)}
              className="px-3 py-1 bg-red-600 text-white text-xs rounded hover:bg-red-700">Reject</button>
          </div>
        </div>
      ))}
    </div>
  );
}

function MemoryExplorer() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<any[]>([]);
  const search = async () => {
    if (!query) return;
    const data = await api.searchMemory(query);
    setResults(data);
  };
  return (
    <div className="bg-white rounded-lg shadow p-4">
      <h2 className="text-lg font-semibold mb-3">Memory Explorer</h2>
      <div className="flex gap-2">
        <input value={query} onChange={(e) => setQuery(e.target.value)}
          className="flex-1 border rounded px-3 py-1 text-sm" placeholder="Search memories..." />
        <button onClick={search} className="px-3 py-1 bg-blue-600 text-white text-sm rounded">Search</button>
      </div>
      <div className="mt-3 space-y-2">
        {results.map((r, i) => (
          <div key={i} className="p-2 bg-gray-50 rounded text-sm">
            <p>{r.content}</p>
            <p className="text-xs text-gray-500">Score: {r.score.toFixed(3)}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

function MetricsPanel({ metrics }: { metrics: Record<string, any> }) {
  return (
    <div className="bg-white rounded-lg shadow p-4">
      <h2 className="text-lg font-semibold mb-3">Metrics</h2>
      <div className="grid grid-cols-2 gap-3">
        {Object.entries(metrics).map(([k, v]) => (
          <div key={k} className="p-2 bg-gray-50 rounded">
            <p className="text-xs text-gray-500">{k}</p>
            <p className="font-semibold text-sm">{typeof v === 'object' ? JSON.stringify(v) : String(v)}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function App() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [selectedTask, setSelectedTask] = useState<string | null>(null);
  const [taskDetail, setTaskDetail] = useState<Task | null>(null);
  const [traces, setTraces] = useState<any[]>([]);
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [metrics, setMetrics] = useState<Record<string, any>>({});
  const [newTask, setNewTask] = useState('');
  const [tab, setTab] = useState<'tasks' | 'approvals' | 'memory' | 'metrics'>('tasks');

  const refresh = async () => {
    try {
      setTasks(await api.getTasks());
      setApprovals(await api.getApprovals());
      setMetrics(await api.getMetrics());
    } catch (e) { console.error(e); }
  };

  useEffect(() => { refresh(); const interval = setInterval(refresh, 5000); return () => clearInterval(interval); }, []);

  useEffect(() => {
    if (selectedTask) {
      api.getTask(selectedTask).then(setTaskDetail);
      api.getTrace(selectedTask).then((d) => setTraces(d.traces));
    }
  }, [selectedTask]);

  const handleCreate = async () => {
    if (!newTask) return;
    await api.createTask(newTask);
    setNewTask('');
    refresh();
  };

  return (
    <div className="min-h-screen bg-gray-100 p-6">
      <div className="max-w-6xl mx-auto">
        <h1 className="text-2xl font-bold mb-4">Relay Dashboard</h1>
        <div className="flex gap-2 mb-4">
          {(['tasks', 'approvals', 'memory', 'metrics'] as const).map((t) => (
            <button key={t} onClick={() => setTab(t)}
              className={`px-4 py-2 rounded text-sm ${tab === t ? 'bg-blue-600 text-white' : 'bg-white text-gray-700'}`}>
              {t.charAt(0).toUpperCase() + t.slice(1)}
            </button>
          ))}
        </div>
        {tab === 'tasks' && (
          <div className="grid grid-cols-2 gap-4">
            <div>
              <div className="flex gap-2 mb-3">
                <input value={newTask} onChange={(e) => setNewTask(e.target.value)}
                  className="flex-1 border rounded px-3 py-2 text-sm"
                  placeholder="Enter task description..."
                  onKeyDown={(e) => e.key === 'Enter' && handleCreate()} />
                <button onClick={handleCreate}
                  className="px-4 py-2 bg-blue-600 text-white rounded text-sm">Create</button>
              </div>
              {selectedTask && taskDetail ? (
                <TaskDetail task={taskDetail} traces={traces} onBack={() => { setSelectedTask(null); setTaskDetail(null); }} />
              ) : (
                <TaskList tasks={tasks} onSelect={setSelectedTask} />
              )}
            </div>
            <MetricsPanel metrics={metrics} />
          </div>
        )}
        {tab === 'approvals' && (
          <ApprovalCenter approvals={approvals}
            onApprove={async (id) => { await api.submitApproval(id, 'approve'); refresh(); }}
            onReject={async (id) => { await api.submitApproval(id, 'reject'); refresh(); }} />
        )}
        {tab === 'memory' && <MemoryExplorer />}
        {tab === 'metrics' && <MetricsPanel metrics={metrics} />}
      </div>
    </div>
  );
}
