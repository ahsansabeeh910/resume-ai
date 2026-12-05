"use client";

import { useState, useEffect, useCallback, useSyncExternalStore } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { Plus, Trash2, ExternalLink, Upload, Kanban } from "lucide-react";
import {
  getResumeSession,
  getServerResumeSession,
  subscribeToResumeSession,
} from "@/lib/resume-session";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const STATUSES = ["Saved", "Applied", "Interview", "Offer", "Rejected"] as const;

const STATUS_COLORS: Record<string, string> = {
  Saved: "#8b5cf6",
  Applied: "#3b82f6",
  Interview: "#06b6d4",
  Offer: "#10b981",
  Rejected: "#ef4444",
};

interface TrackedApp {
  id: number;
  resume_id: number;
  company: string;
  role: string;
  job_url: string | null;
  status: string;
  match_score: number;
  missing_skills: string[];
  notes: string;
  created_at: string | null;
}

export default function TrackerPage() {
  const resumeSession = useSyncExternalStore(
    subscribeToResumeSession,
    getResumeSession,
    getServerResumeSession,
  );
  const resumeId = resumeSession?.id ?? null;
  const resumeToken = resumeSession?.token ?? null;

  const [apps, setApps] = useState<TrackedApp[]>([]);
  const [company, setCompany] = useState("");
  const [role, setRole] = useState("");
  const [jobUrl, setJobUrl] = useState("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState("");

  const loadApps = useCallback(async () => {
    if (!resumeId || !resumeToken) return;
    try {
      const res = await fetch(`${API}/api/tracker?resume_id=${encodeURIComponent(resumeId)}`, {
        headers: { "X-Resume-Token": resumeToken },
      });
      if (!res.ok) throw new Error("Failed to load tracked applications");
      setApps(await res.json());
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not load tracker");
    }
  }, [resumeId, resumeToken]);

  useEffect(() => {
    if (!resumeId || !resumeToken) return;
    let active = true;
    fetch(`${API}/api/tracker?resume_id=${encodeURIComponent(resumeId)}`, {
      headers: { "X-Resume-Token": resumeToken },
    })
      .then((res) => {
        if (!res.ok) throw new Error("Failed to load tracked applications");
        return res.json();
      })
      .then((data) => {
        if (active) setApps(data);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load tracker");
      });
    return () => {
      active = false;
    };
  }, [resumeId, resumeToken]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resumeId || !resumeToken || !company.trim() || !role.trim()) return;
    setError("");
    try {
      const res = await fetch(`${API}/api/tracker`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          resume_id: parseInt(resumeId),
          resume_token: resumeToken,
          company: company.trim(),
          role: role.trim(),
          job_url: jobUrl.trim() || null,
          status: "Saved",
          notes: notes.trim(),
        }),
      });
      if (!res.ok) throw new Error("Could not add application");
      setCompany("");
      setRole("");
      setJobUrl("");
      setNotes("");
      await loadApps();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not create application");
    }
  };

  const handleStatusChange = async (appId: number, newStatus: string) => {
    if (!resumeId || !resumeToken) return;
    try {
      const res = await fetch(`${API}/api/tracker/${appId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          resume_id: parseInt(resumeId),
          resume_token: resumeToken,
          status: newStatus,
        }),
      });
      if (!res.ok) throw new Error("Could not update status");
      await loadApps();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Status update failed");
    }
  };

  const handleDelete = async (appId: number) => {
    if (!resumeId || !resumeToken) return;
    try {
      const res = await fetch(
        `${API}/api/tracker/${appId}?resume_id=${encodeURIComponent(resumeId)}`,
        {
          method: "DELETE",
          headers: { "X-Resume-Token": resumeToken },
        }
      );
      if (!res.ok) throw new Error("Delete failed");
      setApps((prev) => prev.filter((a) => a.id !== appId));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not delete item");
    }
  };

  if (!resumeId || !resumeToken) {
    return (
      <div className="page-content" style={{ textAlign: "center", paddingTop: "4rem" }}>
        <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }}>
          <Kanban size={48} style={{ color: "var(--accent-purple)", marginBottom: "1rem" }} />
          <h2 className="section-title">Upload a Resume to Unlock Your Tracker</h2>
          <p className="section-subtitle">
            Analyze your resume first so tracked applications stay tied to your private session token.
          </p>
          <Link href="/analyze" className="btn btn-primary">
            <Upload size={16} /> Upload Resume
          </Link>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="page-content">
      <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="section-title">Application Kanban Tracker</h1>
        <p className="section-subtitle">
          Track matched job roles across Saved, Applied, Interview, Offer, and Rejected stages
        </p>
      </motion.div>

      {/* Add Application Form */}
      <form onSubmit={handleAdd} className="card" style={{ marginBottom: "1.5rem" }}>
        <h3 style={{ marginBottom: "0.75rem" }}>Add Target Application</h3>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "10px" }}>
          <input
            className="chat-input"
            style={{ padding: "10px 12px" }}
            placeholder="Company *"
            value={company}
            onChange={(e) => setCompany(e.target.value)}
            required
          />
          <input
            className="chat-input"
            style={{ padding: "10px 12px" }}
            placeholder="Role Title *"
            value={role}
            onChange={(e) => setRole(e.target.value)}
            required
          />
          <input
            className="chat-input"
            style={{ padding: "10px 12px" }}
            placeholder="Job Posting URL (optional)"
            value={jobUrl}
            onChange={(e) => setJobUrl(e.target.value)}
          />
          <input
            className="chat-input"
            style={{ padding: "10px 12px" }}
            placeholder="Notes (referral, deadline...)"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          />
        </div>
        <button type="submit" className="btn btn-primary btn-sm" style={{ marginTop: "0.75rem" }}>
          <Plus size={15} /> Add to Saved
        </button>
      </form>

      {error && (
        <div className="card" style={{ marginBottom: "1rem", borderColor: "rgba(239,68,68,0.35)" }}>
          <p style={{ color: "var(--accent-red)" }}>{error}</p>
        </div>
      )}

      {/* 5-Column Kanban Board */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))",
          gap: "1rem",
          alignItems: "start",
        }}
      >
        {STATUSES.map((col) => {
          const colApps = apps.filter((a) => a.status === col);
          return (
            <div
              key={col}
              className="card"
              style={{
                padding: "1rem",
                borderTop: `3px solid ${STATUS_COLORS[col]}`,
                minHeight: "260px",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.85rem" }}>
                <span style={{ fontWeight: 700, fontSize: "0.95rem" }}>{col}</span>
                <span
                  style={{
                    fontSize: "0.75rem",
                    padding: "2px 8px",
                    borderRadius: "999px",
                    background: "rgba(255,255,255,0.06)",
                    color: STATUS_COLORS[col],
                    fontWeight: 600,
                  }}
                >
                  {colApps.length}
                </span>
              </div>

              <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
                {colApps.map((app) => (
                  <div
                    key={app.id}
                    style={{
                      padding: "0.8rem",
                      borderRadius: "10px",
                      background: "rgba(255,255,255,0.03)",
                      border: "1px solid var(--border-color)",
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "6px" }}>
                      <div>
                        <div style={{ fontWeight: 600, fontSize: "0.9rem", color: "#f8fafc" }}>{app.role}</div>
                        <div style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>{app.company}</div>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleDelete(app.id)}
                        title="Remove application"
                        style={{ background: "none", border: "none", color: "var(--text-muted)", cursor: "pointer" }}
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>

                    {app.match_score > 0 && (
                      <div style={{ marginTop: "6px", fontSize: "0.78rem", color: "var(--accent-green)", fontWeight: 600 }}>
                        Match Score: {app.match_score}%
                      </div>
                    )}

                    {app.missing_skills.length > 0 && (
                      <div style={{ marginTop: "6px", fontSize: "0.74rem", color: "var(--accent-orange)" }}>
                        Gaps: {app.missing_skills.slice(0, 3).join(", ")}
                      </div>
                    )}

                    {app.notes && (
                      <p style={{ marginTop: "6px", fontSize: "0.76rem", color: "var(--text-secondary)" }}>
                        {app.notes}
                      </p>
                    )}

                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "0.65rem", gap: "6px" }}>
                      <select
                        value={app.status}
                        onChange={(e) => handleStatusChange(app.id, e.target.value)}
                        style={{
                          background: "#12121a",
                          color: "#e2e8f0",
                          border: "1px solid var(--border-color)",
                          borderRadius: "6px",
                          padding: "4px 6px",
                          fontSize: "0.75rem",
                          flex: 1,
                        }}
                      >
                        {STATUSES.map((st) => (
                          <option key={st} value={st}>{st}</option>
                        ))}
                      </select>
                      {app.job_url && (
                        <a
                          href={app.job_url}
                          target="_blank"
                          rel="noreferrer"
                          title="Open job posting"
                          style={{ color: "var(--accent-cyan)", display: "inline-flex" }}
                        >
                          <ExternalLink size={14} />
                        </a>
                      )}
                    </div>
                  </div>
                ))}

                {colApps.length === 0 && (
                  <p style={{ fontSize: "0.78rem", color: "var(--text-muted)", textAlign: "center", paddingTop: "1rem" }}>
                    No applications here
                  </p>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
