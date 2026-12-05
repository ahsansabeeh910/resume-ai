"use client";

import { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { motion, AnimatePresence } from "framer-motion";
import {
  Upload, CheckCircle, XCircle, User, Mail, Phone, Star,
  Briefcase, GraduationCap, Lightbulb, Loader2, Eye, AlertTriangle, ShieldCheck,
} from "lucide-react";
import {
  RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar,
  ResponsiveContainer,
} from "recharts";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface AtsDiagnostics {
  ats_readability_score: number;
  word_count: number;
  bullet_count: number;
  quantified_metrics_count: number;
  action_verbs_found: string[];
  weak_phrases_found: string[];
  has_github: boolean;
  has_linkedin: boolean;
  raw_text_preview: string;
  tips: string[];
}

interface ResumeData {
  id: number;
  access_token: string;
  file_format?: string;
  name: string | null;
  email: string | null;
  phone: string | null;
  skills: string[];
  categorized_skills: Record<string, string[]>;
  education: { institution: string; degree: string }[];
  experience_years: number;
  no_of_pages: number;
  predicted_field: string;
  candidate_level: string;
  resume_score: number;
  sections: Record<string, boolean>;
  recommended_skills: string[];
  ats_diagnostics?: AtsDiagnostics;
}

export default function AnalyzePage() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ResumeData | null>(null);
  const [error, setError] = useState("");
  const [showRawAts, setShowRawAts] = useState(false);

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (!file) return;

    setLoading(true);
    setError("");
    setResult(null);
    setShowRawAts(false);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch(`${API}/api/resume/upload`, {
        method: "POST",
        body: formData,
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Upload failed");
      }
      const data = await res.json();
      if (!data.id || !data.access_token) {
        throw new Error("The analysis response was incomplete. Please try again.");
      }
      setResult(data);
      localStorage.setItem("resumeId", data.id.toString());
      localStorage.setItem("resumeToken", data.access_token);
      localStorage.setItem("resumeData", JSON.stringify(data));
      window.dispatchEvent(new Event("storage"));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to analyze resume");
    } finally {
      setLoading(false);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
    },
    maxFiles: 1,
    maxSize: 10 * 1024 * 1024,
  });

  const deleteAnalysis = async () => {
    if (!result || !window.confirm("Delete this resume analysis, tracked jobs, and chat history?")) return;

    try {
      const res = await fetch(`${API}/api/resume/${result.id}`, {
        method: "DELETE",
        headers: { "X-Resume-Token": result.access_token },
      });
      if (!res.ok) throw new Error("Could not delete your analysis");
      localStorage.removeItem("resumeId");
      localStorage.removeItem("resumeToken");
      localStorage.removeItem("resumeData");
      window.dispatchEvent(new Event("storage"));
      setResult(null);
      setError("");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not delete your analysis");
    }
  };

  const radarData = result
    ? Object.entries(result.categorized_skills).map(([key, skills]) => ({
        category: key,
        count: skills.length,
      }))
    : [];

  const ats = result?.ats_diagnostics;

  return (
    <div className="page-content">
      <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="section-title">Resume Analyzer & ATS X-Ray</h1>
        <p className="section-subtitle">
          Upload a PDF or Word (.docx) resume for hybrid NLP extraction, ATS readability diagnostics, and skill mapping
        </p>
      </motion.div>

      {!result && (
        <motion.div
          initial={{ opacity: 0, scale: 0.97 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.08 }}
        >
          <div
            {...getRootProps()}
            className={`dropzone ${isDragActive ? "active" : ""}`}
          >
            <input {...getInputProps()} />
            {loading ? (
              <div className="loading-spinner">
                <Loader2 size={32} className="spinner" style={{ animation: "spin 1s linear infinite" }} />
                <p>Running NLP extraction & ATS X-Ray diagnostics...</p>
              </div>
            ) : (
              <>
                <div className="dropzone-icon">
                  <Upload size={48} />
                </div>
                <h3>
                  {isDragActive
                    ? "Drop your resume file here"
                    : "Drag & drop your PDF or DOCX resume"}
                </h3>
                <p>or click to browse files</p>
                <p style={{ color: "var(--text-muted)", fontSize: "0.82rem", marginTop: "0.5rem" }}>
                  Supports .pdf and .docx up to 10 MB (max 10 pages). Private token-isolated session.
                </p>
              </>
            )}
          </div>
        </motion.div>
      )}

      {error && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="card"
          style={{ marginTop: "1rem", borderColor: "rgba(239,68,68,0.35)" }}
        >
          <p style={{ color: "var(--accent-red)" }}>{error}</p>
        </motion.div>
      )}

      <AnimatePresence>
        {result && (
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
          >
            {/* Stats Row */}
            <div className="results-grid" style={{ marginTop: "1.5rem" }}>
              <div className="stat-card">
                <div className="stat-value">{result.resume_score}</div>
                <div className="stat-label">Structure Score</div>
              </div>
              <div className="stat-card">
                <div className="stat-value">{ats ? ats.ats_readability_score : result.resume_score}</div>
                <div className="stat-label">ATS Impact Score</div>
              </div>
              <div className="stat-card">
                <div className="stat-value">{result.skills.length}</div>
                <div className="stat-label">Skills Extracted</div>
              </div>
              <div className="stat-card">
                <div className="stat-value" style={{ fontSize: "1.2rem" }}>
                  {result.predicted_field || "N/A"}
                </div>
                <div className="stat-label">Predicted Field ({(result.file_format || "pdf").toUpperCase()})</div>
              </div>
            </div>

            {/* Basic Info */}
            <div className="card" style={{ marginBottom: "1.5rem" }}>
              <h3 style={{ marginBottom: "1rem", display: "flex", alignItems: "center", gap: "8px" }}>
                <User size={20} /> Candidate Profile
              </h3>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "1rem" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                  <User size={16} style={{ color: "var(--accent-purple)" }} />
                  <span style={{ color: "var(--text-secondary)" }}>Name:</span>
                  <span>{result.name || "Not detected"}</span>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                  <Mail size={16} style={{ color: "var(--accent-blue)" }} />
                  <span style={{ color: "var(--text-secondary)" }}>Email:</span>
                  <span>{result.email || "Not detected"}</span>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                  <Phone size={16} style={{ color: "var(--accent-cyan)" }} />
                  <span style={{ color: "var(--text-secondary)" }}>Phone:</span>
                  <span>{result.phone || "Not detected"}</span>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                  <Briefcase size={16} style={{ color: "var(--accent-green)" }} />
                  <span style={{ color: "var(--text-secondary)" }}>Level:</span>
                  <span>
                    {result.candidate_level} ({result.experience_years} yrs · {result.no_of_pages || 1}p)
                  </span>
                </div>
              </div>
            </div>

            {/* ATS X-Ray Diagnostics Card */}
            {ats && (
              <div className="card" style={{ marginBottom: "1.5rem" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem", marginBottom: "1rem" }}>
                  <h3 style={{ margin: 0, display: "flex", alignItems: "center", gap: "8px" }}>
                    <ShieldCheck size={20} style={{ color: "var(--accent-cyan)" }} /> ATS X-Ray Diagnostics
                  </h3>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => setShowRawAts((prev) => !prev)}
                  >
                    <Eye size={14} />
                    {showRawAts ? "Hide Raw ATS Plain Text" : "Inspect Raw ATS Plain Text"}
                  </button>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: "0.75rem", marginBottom: "1rem" }}>
                  <div style={{ padding: "0.75rem", borderRadius: "10px", background: "rgba(255,255,255,0.03)", border: "1px solid var(--border-color)" }}>
                    <div style={{ fontSize: "1.25rem", fontWeight: 700, color: "var(--accent-purple)" }}>{ats.word_count}</div>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-secondary)" }}>Total Words</div>
                  </div>
                  <div style={{ padding: "0.75rem", borderRadius: "10px", background: "rgba(255,255,255,0.03)", border: "1px solid var(--border-color)" }}>
                    <div style={{ fontSize: "1.25rem", fontWeight: 700, color: ats.quantified_metrics_count >= 3 ? "var(--accent-green)" : "var(--accent-orange)" }}>
                      {ats.quantified_metrics_count}
                    </div>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-secondary)" }}>Quantified Metrics</div>
                  </div>
                  <div style={{ padding: "0.75rem", borderRadius: "10px", background: "rgba(255,255,255,0.03)", border: "1px solid var(--border-color)" }}>
                    <div style={{ fontSize: "1.25rem", fontWeight: 700, color: "var(--accent-cyan)" }}>{ats.action_verbs_found.length}</div>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-secondary)" }}>Strong Action Verbs</div>
                  </div>
                  <div style={{ padding: "0.75rem", borderRadius: "10px", background: "rgba(255,255,255,0.03)", border: "1px solid var(--border-color)" }}>
                    <div style={{ fontSize: "1.25rem", fontWeight: 700, color: ats.weak_phrases_found.length === 0 ? "var(--accent-green)" : "var(--accent-red)" }}>
                      {ats.weak_phrases_found.length}
                    </div>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-secondary)" }}>Weak Clichés</div>
                  </div>
                </div>

                {ats.action_verbs_found.length > 0 && (
                  <div style={{ marginBottom: "0.85rem" }}>
                    <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)", marginBottom: "0.4rem" }}>
                      Strong Verbs Detected:
                    </div>
                    <div className="skills-container">
                      {ats.action_verbs_found.map((verb) => (
                        <span key={verb} className="skill-tag matched">{verb}</span>
                      ))}
                    </div>
                  </div>
                )}

                {ats.weak_phrases_found.length > 0 && (
                  <div style={{ marginBottom: "0.85rem", display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
                    <AlertTriangle size={15} style={{ color: "var(--accent-orange)" }} />
                    <span style={{ fontSize: "0.84rem", color: "var(--accent-orange)" }}>
                      Passive clichés to replace: {ats.weak_phrases_found.join(", ")}
                    </span>
                  </div>
                )}

                <div style={{ marginTop: "0.75rem" }}>
                  <div style={{ fontSize: "0.84rem", fontWeight: 600, marginBottom: "0.35rem" }}>Actionable ATS Tips:</div>
                  <ul style={{ paddingLeft: "1.2rem", color: "var(--text-secondary)", fontSize: "0.86rem", lineHeight: 1.65 }}>
                    {ats.tips.map((tip) => (
                      <li key={tip}>{tip}</li>
                    ))}
                  </ul>
                </div>

                {showRawAts && (
                  <div style={{ marginTop: "1rem" }}>
                    <div style={{ fontSize: "0.82rem", color: "var(--accent-cyan)", marginBottom: "0.35rem", fontWeight: 600 }}>
                      Exact Plain-Text Stream Read by Automated ATS Parsers:
                    </div>
                    <pre
                      style={{
                        background: "rgba(0,0,0,0.45)",
                        border: "1px solid var(--border-color)",
                        borderRadius: "10px",
                        padding: "1rem",
                        fontSize: "0.78rem",
                        color: "#cbd5e1",
                        maxHeight: "260px",
                        overflowY: "auto",
                        whiteSpace: "pre-wrap",
                        fontFamily: "monospace",
                      }}
                    >
                      {ats.raw_text_preview}
                    </pre>
                  </div>
                )}
              </div>
            )}

            {/* Score + Sections */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1.5rem", marginBottom: "1.5rem" }}>
              <div className="card" style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center" }}>
                <div className="score-circle">
                  <svg width="160" height="160" viewBox="0 0 160 160">
                    <circle cx="80" cy="80" r="70" stroke="rgba(255,255,255,0.05)" strokeWidth="10" fill="none" />
                    <circle
                      cx="80" cy="80" r="70"
                      stroke="url(#scoreGrad)"
                      strokeWidth="10"
                      fill="none"
                      strokeDasharray={`${(result.resume_score / 100) * 440} 440`}
                      strokeLinecap="round"
                    />
                    <defs>
                      <linearGradient id="scoreGrad" x1="0" y1="0" x2="1" y2="1">
                        <stop stopColor="#8b5cf6" />
                        <stop offset="1" stopColor="#06b6d4" />
                      </linearGradient>
                    </defs>
                  </svg>
                  <div className="score-text">
                    <div className="score-value">{result.resume_score}</div>
                    <div className="score-label">out of 100</div>
                  </div>
                </div>
              </div>

              <div className="card">
                <h3 style={{ marginBottom: "1rem", display: "flex", alignItems: "center", gap: "8px" }}>
                  <Star size={20} /> Resume Sections
                </h3>
                {Object.entries(result.sections).map(([section, present]) => (
                  <div key={section} className="section-check">
                    <div className={`check-icon ${present ? "present" : "missing"}`}>
                      {present ? <CheckCircle size={14} /> : <XCircle size={14} />}
                    </div>
                    <span style={{ textTransform: "capitalize" }}>{section}</span>
                    <span style={{ marginLeft: "auto", fontSize: "0.8rem", color: present ? "var(--accent-green)" : "var(--accent-orange)" }}>
                      {present ? "Found" : "Missing"}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Skills */}
            <div className="card" style={{ marginBottom: "1.5rem" }}>
              <h3 style={{ marginBottom: "1rem", display: "flex", alignItems: "center", gap: "8px" }}>
                <GraduationCap size={20} /> Skills Found ({result.skills.length})
              </h3>
              <div className="skills-container">
                {result.skills.map((skill) => (
                  <span key={skill} className="skill-tag neutral">{skill}</span>
                ))}
              </div>
            </div>

            {/* Skill Radar Chart */}
            {radarData.length > 0 && (
              <div className="card" style={{ marginBottom: "1.5rem" }}>
                <h3 style={{ marginBottom: "1rem" }}>Skill Distribution Across Domains</h3>
                <ResponsiveContainer width="100%" height={300}>
                  <RadarChart data={radarData}>
                    <PolarGrid stroke="rgba(255,255,255,0.08)" />
                    <PolarAngleAxis dataKey="category" tick={{ fill: "#9ca3af", fontSize: 12 }} />
                    <PolarRadiusAxis tick={{ fill: "#6b7280", fontSize: 10 }} />
                    <Radar
                      name="Skills"
                      dataKey="count"
                      stroke="#8b5cf6"
                      fill="#8b5cf6"
                      fillOpacity={0.22}
                    />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            )}

            {/* Recommended Skills */}
            {result.recommended_skills.length > 0 && (
              <div className="card" style={{ marginBottom: "1.5rem" }}>
                <h3 style={{ marginBottom: "1rem", display: "flex", alignItems: "center", gap: "8px" }}>
                  <Lightbulb size={20} /> High-Demand Skills to Add
                </h3>
                <p style={{ color: "var(--text-secondary)", marginBottom: "1rem", fontSize: "0.9rem" }}>
                  Recommended for <strong style={{ color: "var(--accent-purple)" }}>{result.predicted_field}</strong> roles:
                </p>
                <div className="skills-container">
                  {result.recommended_skills.map((skill) => (
                    <span key={skill} className="skill-tag recommended">{skill}</span>
                  ))}
                </div>
              </div>
            )}

            <button
              onClick={() => { setResult(null); setError(""); }}
              className="btn btn-secondary"
              style={{ marginTop: "0.5rem" }}
            >
              <Upload size={16} /> Upload Another Resume
            </button>
            <button
              onClick={deleteAnalysis}
              className="btn btn-secondary"
              style={{ marginTop: "0.5rem", marginLeft: "0.75rem" }}
            >
              Delete My Analysis
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
