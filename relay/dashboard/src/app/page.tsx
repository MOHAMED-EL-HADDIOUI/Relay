"use client";

import { useEffect, useState } from "react";
import { getAgents, getBenchScores, getFleetOverview, getStatus, getStressScores, getWorkflows } from "@/lib/api";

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
    healthy: "bg-green-100 text-green-800",
    online: "bg-green-100 text-green-800",
    registered: "bg-blue-100 text-blue-800",
    busy: "bg-yellow-100 text-yellow-800",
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
  const [agents, setAgents] = useState<any[]>([]);
  const [fleetOverview, setFleetOverview] = useState<any>(null);
  const [workflows, setWorkflows] = useState<any[]>([]);
  const [benchScores, setBenchScores] = useState<any>(null);
  const [stressScore, setStressScore] = useState<any>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        const [statusRes, fleetRes, agentsRes, wfRes, benchRes, stressRes] = await Promise.allSettled([
          getStatus(),
          getFleetOverview(),
          getAgents(),
          getWorkflows(),
          getBenchScores(),
          getStressScores(),
        ]);

        if (statusRes.status === "fulfilled") setSystemStatus(statusRes.value);
        if (fleetRes.status === "fulfilled") setFleetOverview(fleetRes.value);
        if (agentsRes.status === "fulfilled") setAgents(agentsRes.value || []);
        if (wfRes.status === "fulfilled") setWorkflows(wfRes.value.workflows || []);
        if (benchRes.status === "fulfilled") setBenchScores(benchRes.value.latest_scores || null);
        if (stressRes.status === "fulfilled") setStressScore(stressRes.value.latest_score || null);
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

  const onlineCount = agents.filter((a) => a.status === "online" || a.status === "registered").length;

  const metrics: MetricCard[] = [
    {
      title: "System Status",
      value: systemStatus?.status || "--",
      change: systemStatus?.version ? `v${systemStatus.version}` : undefined,
      trend: systemStatus?.status === "healthy" || systemStatus?.status === "running" ? "up" : undefined,
      loading,
      error: !!error,
    },
    {
      title: "Registered Agents",
      value: fleetOverview?.total ?? agents.length ?? 0,
      change: fleetOverview?.supervisor_agents ? `${fleetOverview.supervisor_agents} supervisor(s)` : undefined,
      trend: fleetOverview?.total > 0 ? "up" : undefined,
      loading,
      error: !!error,
    },
    {
      title: "Agents Online",
      value: onlineCount || 0,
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
      value: stressScore?.overall_score !== undefined ? `${stressScore.overall_score}/100` : "--",
      change: stressScore?.grade ? `Grade ${stressScore.grade}` : undefined,
      trend: stressScore?.overall_score !== undefined && stressScore.overall_score >= 80 ? "up" : undefined,
      loading,
      error: !!error,
    },
  ];

  const benchEntries = benchScores?.per_category
    ? Object.entries(benchScores.per_category)
    : [];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-6">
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
            ) : agents.length === 0 ? (
              <p className="text-gray-500 text-sm">No agents registered</p>
            ) : (
              <table className="w-full">
                <thead>
                  <tr className="text-left text-sm text-gray-500">
                    <th className="pb-3">Name</th>
                    <th className="pb-3">Type</th>
                    <th className="pb-3">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {agents.map((agent) => (
                    <tr key={agent.agent_id} className="border-t border-gray-100">
                      <td className="py-3 text-sm font-medium text-gray-900">{agent.name}</td>
                      <td className="py-3 text-sm text-gray-500">{agent.agent_type}</td>
                      <td className="py-3">
                        <StatusBadge status={agent.status || "registered"} />
                      </td>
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
          ) : !benchScores ? (
            <p className="text-gray-500 text-sm">No benchmark runs recorded</p>
          ) : (
            <div className="space-y-3">
              {benchScores.overall_accuracy !== undefined && (
                <div className="flex justify-between text-sm">
                  <span className="text-gray-600">Overall accuracy</span>
                  <span className="font-medium">{Math.round(benchScores.overall_accuracy * 100)}%</span>
                </div>
              )}
              {benchScores.avg_score !== undefined && (
                <div className="flex justify-between text-sm">
                  <span className="text-gray-600">Average score</span>
                  <span className="font-medium">{benchScores.avg_score.toFixed(2)}</span>
                </div>
              )}
              {benchEntries.length > 0 && (
                <>
                  <div className="pt-2 border-t border-gray-100">
                    <p className="text-xs text-gray-500 mb-2">Per category</p>
                    {benchEntries.map(([key, value]) => (
                      <div key={key} className="flex justify-between text-sm">
                        <span className="text-gray-600 capitalize">{key.replace(/_/g, " ")}</span>
                        <span className="font-medium">{Math.round((value as number) * 100)}%</span>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          )}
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
              <span className="text-gray-600">Registered agents</span>
              <span className="font-medium">{fleetOverview?.total ?? 0}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">Supervisors</span>
              <span className="font-medium">{fleetOverview?.supervisor_agents ?? 0}</span>
            </div>
            {fleetOverview?.by_type && Object.keys(fleetOverview.by_type).length > 0 && (
              <div className="pt-2 border-t border-gray-100">
                {Object.entries(fleetOverview.by_type).map(([type, count]) => (
                  <div key={type} className="flex justify-between">
                    <span className="text-gray-600 capitalize">{type}</span>
                    <span className="font-medium">{count as number}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-4">Stress / Reliability</h3>
          {loading ? (
            <div className="space-y-2">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-6 bg-gray-100 rounded animate-pulse"></div>
              ))}
            </div>
          ) : !stressScore ? (
            <p className="text-gray-500 text-sm">No stress runs recorded</p>
          ) : (
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-600">Overall</span>
                <span className="font-medium">
                  {stressScore.overall_score !== undefined ? `${stressScore.overall_score}/100` : "--"}
                </span>
              </div>
              {stressScore.grade && (
                <div className="flex justify-between">
                  <span className="text-gray-600">Grade</span>
                  <span className="font-medium">{stressScore.grade}</span>
                </div>
              )}
              {stressScore.breakdown && Object.keys(stressScore.breakdown).length > 0 && (
                <div className="pt-2 border-t border-gray-100">
                  {Object.entries(stressScore.breakdown).map(([key, value]) => (
                    <div key={key} className="flex justify-between">
                      <span className="text-gray-600 capitalize">{key.replace(/_/g, " ")}</span>
                      <span className="font-medium">{value as number}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}