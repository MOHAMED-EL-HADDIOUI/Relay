"use client";

import { useEffect, useState } from "react";
import { getStatus, getAgentFleet, getWorkflows, getBenchScores, getStressScores } from "@/lib/api";

interface MetricCard {
  title: string;
  value: string | number;
  change?: string;
  trend?: "up" | "down" | "neutral";
  loading?: boolean;
  error?: boolean;
}

function MetricCard({ title, value, change, trend, loading, error }: MetricCard) {
  if (loading) {
    return (
      <div className="bg-white rounded-lg border border-gray-200 p-6 animate-pulse">
        <p className="text-sm font-medium text-gray-500">{title}</p>
        <div className="h-8 bg-gray-200 rounded mt-2 w-24"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white rounded-lg border border-red-200 p-6">
        <p className="text-sm font-medium text-gray-500">{title}</p>
        <p className="text-2xl font-bold text-red-400 mt-2">--</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg border border-gray-200 p-6">
      <p className="text-sm font-medium text-gray-500">{title}</p>
      <p className="text-2xl font-bold text-gray-900 mt-2">{value}</p>
      {change && (
        <p
          className={`text-sm mt-2 ${
            trend === "up"
              ? "text-green-600"
              : trend === "down"
              ? "text-red-600"
              : "text-gray-500"
          }`}
        >
          {change}
        </p>
      )}
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    running: "bg-green-100 text-green-800",
    online: "bg-green-100 text-green-800",
    completed: "bg-green-100 text-green-800",
    healthy: "bg-green-100 text-green-800",
    failed: "bg-red-100 text-red-800",
    offline: "bg-gray-100 text-gray-800",
    pending: "bg-yellow-100 text-yellow-800",
  };

  return (
    <span
      className={`px-2 py-1 text-xs font-medium rounded-full ${
        colors[status] || "bg-gray-100 text-gray-800"
      }`}
    >
      {status}
    </span>
  );
}

export default function DashboardPage() {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [systemStatus, setSystemStatus] = useState<any>(null);
  const [fleet, setFleet] = useState<any[]>([]);
  const [workflows, setWorkflows] = useState<any[]>([]);
  const [benchScores, setBenchScores] = useState<Record<string, number>>({});
  const [stressScore, setStressScore] = useState<number | null>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        const [statusRes, fleetRes, wfRes, benchRes, stressRes] = await Promise.allSettled([
          getStatus(),
          getAgentFleet(),
          getWorkflows(),
          getBenchScores(),
          getStressScores(),
        ]);

        if (statusRes.status === "fulfilled") setSystemStatus(statusRes.value);
        if (fleetRes.status === "fulfilled") setFleet(fleetRes.value.fleet || []);
        if (wfRes.status === "fulfilled") setWorkflows(wfRes.value.workflows || []);
        if (benchRes.status === "fulfilled") setBenchScores(benchRes.value.latest_scores || {});
        if (stressRes.status === "fulfilled") setStressScore(stressRes.value.latest_score?.overall || null);
      } catch (e) {
        setError("Failed to load dashboard data");
      } finally {
        setLoading(false);
      }
    }
    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  const metrics: MetricCard[] = [
    {
      title: "System Status",
      value: systemStatus?.status || "--",
      change: systemStatus?.version ? `v${systemStatus.version}` : undefined,
      trend: systemStatus?.status === "running" ? "up" : undefined,
      loading,
      error: !!error,
    },
    {
      title: "Active Agents",
      value: fleet.length || 0,
      change: fleet.length > 0 ? `${fleet.filter((a) => a.status === "online").length} online` : undefined,
      trend: fleet.length > 0 ? "up" : undefined,
      loading,
      error: !!error,
    },
    {
      title: "Workflows Defined",
      value: workflows.length || 0,
      loading,
      error: !!error,
    },
    {
      title: "Reliability Score",
      value: stressScore !== null ? `${stressScore}/100` : "--",
      change: stressScore !== null ? (stressScore >= 90 ? "Grade A" : "Grade B") : undefined,
      trend: stressScore !== null && stressScore >= 90 ? "up" : undefined,
      loading,
      error: !!error,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {metrics.map((metric, i) => (
          <MetricCard key={i} {...metric} />
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg border border-gray-200">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-semibold text-gray-800">Agent Fleet</h3>
          </div>
          <div className="p-6">
            {loading ? (
              <div className="space-y-3">
                {[1, 2, 3].map((i) => (
                  <div key={i} className="h-10 bg-gray-100 rounded animate-pulse"></div>
                ))}
              </div>
            ) : fleet.length === 0 ? (
              <p className="text-gray-500 text-sm">No agents registered</p>
            ) : (
              <table className="w-full">
                <thead>
                  <tr className="text-left text-sm text-gray-500">
                    <th className="pb-3">Name</th>
                    <th className="pb-3">Type</th>
                    <th className="pb-3">Status</th>
                    <th className="pb-3 text-right">Tasks</th>
                  </tr>
                </thead>
                <tbody>
                  {fleet.map((agent) => (
                    <tr key={agent.name} className="border-t border-gray-100">
                      <td className="py-3 text-sm font-medium text-gray-900">{agent.name}</td>
                      <td className="py-3 text-sm text-gray-500">{agent.agent_type}</td>
                      <td className="py-3">
                        <StatusBadge status={agent.status || "online"} />
                      </td>
                      <td className="py-3 text-sm text-gray-500 text-right">{agent.tasks_completed || 0}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>

        <div className="bg-white rounded-lg border border-gray-200">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-semibold text-gray-800">Workflows</h3>
          </div>
          <div className="p-6">
            {loading ? (
              <div className="space-y-3">
                {[1, 2, 3].map((i) => (
                  <div key={i} className="h-10 bg-gray-100 rounded animate-pulse"></div>
                ))}
              </div>
            ) : workflows.length === 0 ? (
              <p className="text-gray-500 text-sm">No workflows defined</p>
            ) : (
              <table className="w-full">
                <thead>
                  <tr className="text-left text-sm text-gray-500">
                    <th className="pb-3">Name</th>
                    <th className="pb-3">Steps</th>
                    <th className="pb-3">Version</th>
                    <th className="pb-3 text-right">Usage</th>
                  </tr>
                </thead>
                <tbody>
                  {workflows.map((wf) => (
                    <tr key={wf.name} className="border-t border-gray-100">
                      <td className="py-3 text-sm font-medium text-gray-900">{wf.name}</td>
                      <td className="py-3 text-sm text-gray-500">{wf.steps_count || 0}</td>
                      <td className="py-3 text-sm text-gray-500">{wf.version}</td>
                      <td className="py-3 text-sm text-gray-500 text-right">{wf.usage_count || 0}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-4">Bench Scores</h3>
          {loading ? (
            <div className="space-y-2">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-6 bg-gray-100 rounded animate-pulse"></div>
              ))}
            </div>
          ) : Object.keys(benchScores).length === 0 ? (
            <p className="text-gray-500 text-sm">No benchmark data</p>
          ) : (
            <div className="space-y-2">
              {Object.entries(benchScores).map(([key, value]) => (
                <div key={key} className="flex justify-between text-sm">
                  <span className="text-gray-600 capitalize">{key.replace(/_/g, " ")}</span>
                  <span className="font-medium">{value}%</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-4">Quick Actions</h3>
          <div className="space-y-2">
            <a href="/agents" className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 rounded-lg">
              Manage Agents
            </a>
            <a href="/workflows" className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 rounded-lg">
              View Workflows
            </a>
            <a href="/budgets" className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 rounded-lg">
              Budget & Usage
            </a>
            <a href="/policies" className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 rounded-lg">
              Policies
            </a>
            <a href="/secrets" className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 rounded-lg">
              Secrets
            </a>
          </div>
        </div>

        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-4">System Info</h3>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-gray-600">Version</span>
              <span className="font-medium">{systemStatus?.version || "--"}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">Status</span>
              <StatusBadge status={systemStatus?.status || "unknown"} />
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">API Docs</span>
              <a href="/docs" className="text-relay-600 hover:underline" target="_blank">
                Swagger UI
              </a>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">Metrics</span>
              <a href="/metrics" className="text-relay-600 hover:underline" target="_blank">
                Prometheus
              </a>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
