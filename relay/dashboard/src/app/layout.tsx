import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Relay Dashboard",
  description: "Relay Platform - Multi-Agent Intelligence Dashboard",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="bg-gray-50 antialiased">
        <div className="flex h-screen">
          <aside className="w-64 bg-white border-r border-gray-200 flex flex-col">
            <div className="p-6 border-b border-gray-200">
              <h1 className="text-xl font-bold text-relay-700">Relay</h1>
              <p className="text-xs text-gray-500 mt-1">Multi-Agent Platform</p>
            </div>
            <nav className="flex-1 p-4 space-y-1">
              <a href="/" className="flex items-center px-3 py-2 text-sm font-medium text-gray-700 rounded-lg hover:bg-gray-100">
                Dashboard
              </a>
              <a href="/agents" className="flex items-center px-3 py-2 text-sm font-medium text-gray-700 rounded-lg hover:bg-gray-100">
                Agents
              </a>
              <a href="/workflows" className="flex items-center px-3 py-2 text-sm font-medium text-gray-700 rounded-lg hover:bg-gray-100">
                Workflows
              </a>
              <a href="/budgets" className="flex items-center px-3 py-2 text-sm font-medium text-gray-700 rounded-lg hover:bg-gray-100">
                Budgets
              </a>
              <a href="/policies" className="flex items-center px-3 py-2 text-sm font-medium text-gray-700 rounded-lg hover:bg-gray-100">
                Policies
              </a>
              <a href="/secrets" className="flex items-center px-3 py-2 text-sm font-medium text-gray-700 rounded-lg hover:bg-gray-100">
                Secrets
              </a>
              <a href="/approvals" className="flex items-center px-3 py-2 text-sm font-medium text-gray-700 rounded-lg hover:bg-gray-100">
                Approvals
              </a>
              <a href="/audit" className="flex items-center px-3 py-2 text-sm font-medium text-gray-700 rounded-lg hover:bg-gray-100">
                Audit Log
              </a>
            </nav>
            <div className="p-4 border-t border-gray-200">
              <div className="flex items-center space-x-3">
                <div className="w-8 h-8 bg-relay-100 rounded-full flex items-center justify-center">
                  <span className="text-sm font-medium text-relay-700">A</span>
                </div>
                <div>
                  <p className="text-sm font-medium text-gray-700">Admin</p>
                  <p className="text-xs text-gray-500">admin@relay.dev</p>
                </div>
              </div>
            </div>
          </aside>
          <main className="flex-1 overflow-auto">
            <header className="bg-white border-b border-gray-200 px-6 py-4">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold text-gray-800">Dashboard</h2>
                <div className="flex items-center space-x-4">
                  <span className="text-sm text-gray-500">v3.0.0</span>
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                </div>
              </div>
            </header>
            <div className="p-6">{children}</div>
          </main>
        </div>
      </body>
    </html>
  );
}
