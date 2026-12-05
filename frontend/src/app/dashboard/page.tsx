"use client";

import { useState, useEffect, useSyncExternalStore } from "react";
import { motion } from "framer-motion";
import { BarChart3, Users, Star, TrendingUp } from "lucide-react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  PieChart, Pie, Cell,
  ResponsiveContainer,
} from "recharts";
import {
  getResumeSession,
  getServerResumeSession,
  subscribeToResumeSession,
} from "@/lib/resume-session";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const COLORS = ["#8b5cf6", "#3b82f6", "#06b6d4", "#10b981", "#f59e0b", "#ec4899"];

interface DashboardData {
  total_resumes: number;
  average_score: number;
  top_skills: { name: string; count: number }[];
  field_distribution: { name: string; count: number }[];
  level_distribution: { name: string; count: number }[];
  recent_analyses: {
    id: number;
    name: string;
    field: string;
    score: number;
    level: string;
    date: string;
  }[];
}

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const resumeSession = useSyncExternalStore(
    subscribeToResumeSession,
    getResumeSession,
    getServerResumeSession,
  );

  useEffect(() => {
    if (!resumeSession) return;

    fetch(`${API}/api/dashboard/stats?resume_id=${encodeURIComponent(resumeSession.id)}`, {
      headers: { "X-Resume-Token": resumeSession.token },
    })
      .then((res) => res.json())
      .then(setData)
      .catch(() => setData(null));
  }, [resumeSession]);

  if (!data || data.total_resumes === 0) {
    return (
      <div className="page-content" style={{ textAlign: "center", paddingTop: "4rem" }}>
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
          <div style={{ fontSize: "4rem", marginBottom: "1rem" }}>📊</div>
          <h2 className="section-title">No Data Yet</h2>
          <p className="section-subtitle">
            Analyze some resumes first! The dashboard will populate with insights automatically.
          </p>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="page-content">
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="section-title">📊 Analytics Dashboard</h1>
        <p className="section-subtitle">
          Insights from your current resume analysis
        </p>
      </motion.div>

      {/* Stats Cards */}
      <motion.div
        className="dashboard-grid"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
      >
        <div className="stat-card">
          <Users size={20} style={{ color: "var(--accent-purple)", marginBottom: "8px" }} />
          <div className="stat-value">{data.total_resumes}</div>
          <div className="stat-label">Total Resumes</div>
        </div>
        <div className="stat-card">
          <Star size={20} style={{ color: "var(--accent-blue)", marginBottom: "8px" }} />
          <div className="stat-value">{data.average_score}</div>
          <div className="stat-label">Avg Score</div>
        </div>
        <div className="stat-card">
          <TrendingUp size={20} style={{ color: "var(--accent-green)", marginBottom: "8px" }} />
          <div className="stat-value">{data.top_skills.length}</div>
          <div className="stat-label">Unique Skills</div>
        </div>
        <div className="stat-card">
          <BarChart3 size={20} style={{ color: "var(--accent-cyan)", marginBottom: "8px" }} />
          <div className="stat-value">{data.field_distribution.length}</div>
          <div className="stat-label">Fields Detected</div>
        </div>
      </motion.div>

      {/* Charts */}
      <motion.div
        className="chart-grid"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
      >
        {/* Top Skills Bar Chart */}
        <div className="dashboard-chart">
          <h3 style={{ marginBottom: "1rem" }}>🏆 Top Skills</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={data.top_skills.slice(0, 8)}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="name" tick={{ fill: "#9ca3af", fontSize: 11 }} angle={-45} textAnchor="end" height={80} />
              <YAxis tick={{ fill: "#9ca3af", fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  background: "#1a1a2e",
                  border: "1px solid rgba(255,255,255,0.1)",
                  borderRadius: "8px",
                  color: "#f0f0f5",
                }}
              />
              <Bar dataKey="count" fill="url(#barGrad)" radius={[4, 4, 0, 0]} />
              <defs>
                <linearGradient id="barGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#8b5cf6" />
                  <stop offset="100%" stopColor="#3b82f6" />
                </linearGradient>
              </defs>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Field Distribution Pie Chart */}
        <div className="dashboard-chart">
          <h3 style={{ marginBottom: "1rem" }}>📂 Field Distribution</h3>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={data.field_distribution}
                dataKey="count"
                nameKey="name"
                cx="50%"
                cy="50%"
                outerRadius={100}
                label={({ name, percent = 0 }) => `${name} ${(percent * 100).toFixed(0)}%`}
              >
                {data.field_distribution.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{
                  background: "#1a1a2e",
                  border: "1px solid rgba(255,255,255,0.1)",
                  borderRadius: "8px",
                  color: "#f0f0f5",
                }}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </motion.div>

      {/* Recent Analyses Table */}
      <motion.div
        className="card"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.3 }}
      >
        <h3 style={{ marginBottom: "1rem" }}>📋 Your Current Analysis</h3>
        <table className="data-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Field</th>
              <th>Level</th>
              <th>Score</th>
              <th>Date</th>
            </tr>
          </thead>
          <tbody>
            {data.recent_analyses.map((r) => (
              <tr key={r.id}>
                <td>{r.name}</td>
                <td>{r.field}</td>
                <td>{r.level}</td>
                <td>
                  <span style={{
                    color: r.score >= 70 ? "var(--accent-green)" : r.score >= 40 ? "var(--accent-orange)" : "var(--accent-red)",
                    fontWeight: 600,
                  }}>
                    {r.score}
                  </span>
                </td>
                <td style={{ color: "var(--text-muted)" }}>{r.date}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </motion.div>
    </div>
  );
}
