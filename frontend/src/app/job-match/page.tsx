"use client";

import { useState, useCallback, useEffect } from "react";
import { useDropzone } from "react-dropzone";
import { motion, AnimatePresence } from "framer-motion";
import {
  Upload, Target, Loader2, CheckCircle, ArrowRight, Link2, Sparkles, Download, BookmarkPlus,
} from "lucide-react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface ShapItem {
  feature: string;
  shap_value: number;
  impact: "positive" | "negative";
  reason: string;
}

interface MatchResult {
  overall_score: number;
  tfidf_score: number;
  semantic_score: number;
  skill_overlap_score: number;
  match_level: string;
  matching_skills: string[];
  missing_skills: string[];
  extra_skills: string[];
  total_job_skills: number;
  total_resume_skills: number;
  shap_explanation?: ShapItem[];
  shap_base_value?: number;
}

interface TailorData {
  candidate_name: string;
  current_score: number;
  projected_score: number;
  score_lift: number;
  tailored_summary: string;
  priority_keywords_to_add: string[];
  bullet_rewrites: {
    original: string;
    rewritten: string;
    keywords_added: string[];
  }[];
}

export default function JobMatchPage() {
  const [jobUrl, setJobUrl] = useState("");
  const [fetchingUrl, setFetchingUrl] = useState(false);
  const [jobTitleHint, setJobTitleHint] = useState("");
  const [jobDesc, setJobDesc] = useState("");
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [useNewUpload, setUseNewUpload] = useState(false);
  const [hasStoredResume, setHasStoredResume] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<MatchResult | null>(null);
  const [tailorLoading, setTailorLoading] = useState(false);
  const [tailorResult, setTailorResult] = useState<TailorData | null>(null);
  const [companyInput, setCompanyInput] = useState("");
  const [roleInput, setRoleInput] = useState("");
  const [savedNotice, setSavedNotice] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const syncStored = () => {
      setHasStoredResume(
        Boolean(localStorage.getItem("resumeId") && localStorage.getItem("resumeToken"))
      );
    };
    syncStored();
    window.addEventListener("storage", syncStored);
    return () => window.removeEventListener("storage", syncStored);
  }, []);

  const onDrop = useCallback((files: File[]) => {
    if (files[0]) {
      setResumeFile(files[0]);
      setUseNewUpload(true);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
    },
    maxFiles: 1,
  });

  const handleFetchJobUrl = async () => {
    if (!jobUrl.trim()) {
      setError("Enter a public job posting URL first.");
      return;
    }
    setFetchingUrl(true);
    setError("");
    try {
      const res = await fetch(`${API}/api/job-match/fetch-url`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: jobUrl.trim() }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Could not fetch job URL");
      }
      const data = await res.json();
      setJobDesc(data.job_description);
      setJobTitleHint(data.title || "");
      if (!roleInput && data.title) {
        setRoleInput(data.title.slice(0, 90));
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to import job URL");
    } finally {
      setFetchingUrl(false);
    }
  };

  const handleMatch = async () => {
    if (!jobDesc.trim()) {
      setError("Please enter or import a job description.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);
    setTailorResult(null);
    setSavedNotice("");

    try {
      const resumeId = localStorage.getItem("resumeId");
      const resumeToken = localStorage.getItem("resumeToken");

      if (resumeId && resumeToken && !useNewUpload && !resumeFile) {
        const res = await fetch(`${API}/api/job-match`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            resume_id: parseInt(resumeId),
            resume_token: resumeToken,
            job_description: jobDesc,
          }),
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Match failed");
        setResult(await res.json());
      } else if (resumeFile) {
        const formData = new FormData();
        formData.append("file", resumeFile);
        const uploadRes = await fetch(`${API}/api/resume/upload`, {
          method: "POST",
          body: formData,
        });
        if (!uploadRes.ok) throw new Error("Resume upload failed");
        const resumeData = await uploadRes.json();
        if (!resumeData.id || !resumeData.access_token) throw new Error("Resume upload did not return an access token");
        localStorage.setItem("resumeId", resumeData.id.toString());
        localStorage.setItem("resumeToken", resumeData.access_token);
        localStorage.setItem("resumeData", JSON.stringify(resumeData));
        setHasStoredResume(true);
        window.dispatchEvent(new Event("storage"));
        setUseNewUpload(false);

        const res = await fetch(`${API}/api/job-match`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            resume_id: resumeData.id,
            resume_token: resumeData.access_token,
            job_description: jobDesc,
          }),
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Match failed");
        setResult(await res.json());
      } else {
        setError("Please upload a resume first (or analyze one on the Analyze page).");
        setLoading(false);
        return;
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Job matching failed");
    } finally {
      setLoading(false);
    }
  };

  const handleTailorResume = async () => {
    const resumeId = localStorage.getItem("resumeId");
    const resumeToken = localStorage.getItem("resumeToken");
    if (!resumeId || !resumeToken || !jobDesc.trim()) return;

    setTailorLoading(true);
    setError("");
    try {
      const res = await fetch(`${API}/api/job-match/tailor`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          resume_id: parseInt(resumeId),
          resume_token: resumeToken,
          job_description: jobDesc,
        }),
      });
      if (!res.ok) throw new Error((await res.json()).detail || "Tailoring failed");
      setTailorResult(await res.json());
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to generate tailored bullets");
    } finally {
      setTailorLoading(false);
    }
  };

  const handleExportTailored = () => {
    if (!tailorResult) return;
    const md = [
      `# ATS-Tailored Resume Kit — ${tailorResult.candidate_name}`,
      `- Current Match Score: ${tailorResult.current_score}%`,
      `- Projected Score After Tailoring: ${tailorResult.projected_score}% (+${tailorResult.score_lift}%)`,
      "",
      "## Tailored Professional Summary",
      tailorResult.tailored_summary,
      "",
      "## Priority Missing Keywords",
      tailorResult.priority_keywords_to_add.map((k) => `- ${k}`).join("\n"),
      "",
      "## STAR Bullet Upgrades",
      ...tailorResult.bullet_rewrites.flatMap((b, i) => [
        `### Bullet ${i + 1}`,
        `- **Before:** ${b.original}`,
        `- **After:** ${b.rewritten}`,
        "",
      ]),
    ].join("\n");

    const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "Tailored_ATS_Resume_Kit.md";
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleSaveToTracker = async () => {
    const resumeId = localStorage.getItem("resumeId");
    const resumeToken = localStorage.getItem("resumeToken");
    if (!resumeId || !resumeToken || !result) return;

    const company = companyInput.trim() || "Target Company";
    const role = roleInput.trim() || jobTitleHint || "Target Role";
    try {
      const res = await fetch(`${API}/api/tracker`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          resume_id: parseInt(resumeId),
          resume_token: resumeToken,
          company,
          role,
          job_url: jobUrl.trim() || null,
          status: "Saved",
          match_score: result.overall_score,
          missing_skills: result.missing_skills,
          notes: `TF-IDF: ${result.tfidf_score}% | Semantic: ${result.semantic_score}% | Skill Overlap: ${result.skill_overlap_score}%`,
        }),
      });
      if (!res.ok) throw new Error("Failed to save to tracker");
      setSavedNotice(`Saved "${role}" at ${company} to your Kanban Tracker!`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not save application");
    }
  };

  const getBarClass = (level: string) => {
    switch (level) {
      case "Excellent Match": return "excellent";
      case "Good Match": return "good";
      case "Partial Match": return "partial";
      default: return "low";
    }
  };

  return (
    <div className="page-content">
      <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="section-title">3-Signal Job Match & Tailoring Studio</h1>
        <p className="section-subtitle">
          Import a live job URL or paste a JD to inspect Lexical + Semantic + Skill alignment, SHAP explanations, and STAR rewrites
        </p>
      </motion.div>

      {!result && (
        <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.08 }}>
          <div className="match-layout">
            {/* Resume Upload / Status */}
            <div className="card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
                <h3 style={{ margin: 0 }}>Your Resume</h3>
                {hasStoredResume && !useNewUpload && (
                  <button
                    type="button"
                    onClick={() => {
                      setUseNewUpload(true);
                      setResumeFile(null);
                    }}
                    className="btn btn-secondary btn-sm"
                  >
                    <Upload size={14} /> Upload Different
                  </button>
                )}
                {hasStoredResume && useNewUpload && (
                  <button
                    type="button"
                    onClick={() => {
                      setUseNewUpload(false);
                      setResumeFile(null);
                    }}
                    className="btn btn-secondary btn-sm"
                  >
                    Use Previous
                  </button>
                )}
              </div>

              {hasStoredResume && !useNewUpload ? (
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: "8px", color: "var(--accent-green)", marginBottom: "0.75rem" }}>
                    <CheckCircle size={20} />
                    <span>Resume loaded from active session</span>
                  </div>
                  <p style={{ color: "var(--text-secondary)", fontSize: "0.84rem" }}>
                    Need to test a different resume? Click <strong>Upload Different</strong> above to drop a new PDF or DOCX.
                  </p>
                </div>
              ) : (
                <div {...getRootProps()} className={`dropzone ${isDragActive ? "active" : ""}`} style={{ padding: "2rem" }}>
                  <input {...getInputProps()} />
                  <Upload size={32} style={{ color: "var(--accent-purple)", marginBottom: "0.5rem" }} />
                  <p>{resumeFile ? `Selected: ${resumeFile.name}` : "Drop PDF or DOCX resume here (or click to browse)"}</p>
                </div>
              )}
            </div>

            {/* Job Description + Live URL Importer */}
            <div className="card">
              <h3 style={{ marginBottom: "0.75rem" }}>Target Job Description</h3>

              <div style={{ display: "flex", gap: "8px", marginBottom: "0.75rem" }}>
                <input
                  type="url"
                  className="chat-input"
                  style={{ flex: 1, padding: "10px 12px", fontSize: "0.86rem" }}
                  placeholder="Optional: Paste live job posting URL (Greenhouse, Lever, company site)..."
                  value={jobUrl}
                  onChange={(e) => setJobUrl(e.target.value)}
                />
                <button
                  type="button"
                  onClick={handleFetchJobUrl}
                  disabled={fetchingUrl || !jobUrl.trim()}
                  className="btn btn-secondary btn-sm"
                >
                  {fetchingUrl ? <Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} /> : <Link2 size={14} />}
                  Import URL
                </button>
              </div>

              {jobTitleHint && (
                <p style={{ fontSize: "0.8rem", color: "var(--accent-cyan)", marginBottom: "0.5rem" }}>
                  Imported: {jobTitleHint}
                </p>
              )}

              <textarea
                className="textarea-field"
                placeholder="Or paste the job description directly here..."
                value={jobDesc}
                onChange={(e) => setJobDesc(e.target.value)}
              />
            </div>
          </div>

          <button
            className="btn btn-primary"
            onClick={handleMatch}
            disabled={loading}
            style={{ width: "100%", justifyContent: "center" }}
          >
            {loading ? (
              <>
                <Loader2 size={18} style={{ animation: "spin 1s linear infinite" }} />
                Computing 3-Signal Alignment & SHAP Values...
              </>
            ) : (
              <>
                <Target size={18} />
                Analyze Job Match
                <ArrowRight size={18} />
              </>
            )}
          </button>
        </motion.div>
      )}

      {error && (
        <div className="card" style={{ marginTop: "1rem", borderColor: "rgba(239,68,68,0.35)" }}>
          <p style={{ color: "var(--accent-red)" }}>{error}</p>
        </div>
      )}

      <AnimatePresence>
        {result && (
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
            style={{ marginTop: "1.5rem" }}
          >
            {/* 4-Card 3-Signal Score Breakdown */}
            <div className="results-grid">
              <div className="stat-card">
                <div className="stat-value">{result.overall_score}%</div>
                <div className="stat-label">Overall Match</div>
              </div>
              <div className="stat-card">
                <div className="stat-value">{result.tfidf_score}%</div>
                <div className="stat-label">Lexical TF-IDF (45%)</div>
              </div>
              <div className="stat-card">
                <div className="stat-value">{result.semantic_score}%</div>
                <div className="stat-label">Semantic Align (20%)</div>
              </div>
              <div className="stat-card">
                <div className="stat-value">{result.skill_overlap_score}%</div>
                <div className="stat-label">Skill Overlap (35%)</div>
              </div>
            </div>

            {/* Match Level Bar */}
            <div className="card" style={{ marginBottom: "1.5rem" }}>
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "6px" }}>
                <span style={{ fontWeight: 600 }}>{result.match_level}</span>
                <span style={{ color: "var(--text-secondary)" }}>{result.overall_score}%</span>
              </div>
              <div className="match-bar">
                <div
                  className={`match-bar-fill ${getBarClass(result.match_level)}`}
                  style={{ width: `${result.overall_score}%` }}
                />
              </div>
            </div>

            {/* Quick Save to Application Kanban Tracker */}
            <div className="card" style={{ marginBottom: "1.5rem" }}>
              <h3 style={{ marginBottom: "0.75rem", display: "flex", alignItems: "center", gap: "8px" }}>
                <BookmarkPlus size={18} style={{ color: "var(--accent-cyan)" }} /> Save Role to Application Tracker
              </h3>
              <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
                <input
                  className="chat-input"
                  style={{ flex: "1 1 180px", padding: "9px 12px" }}
                  placeholder="Company name (e.g., Google, Stripe)"
                  value={companyInput}
                  onChange={(e) => setCompanyInput(e.target.value)}
                />
                <input
                  className="chat-input"
                  style={{ flex: "1 1 200px", padding: "9px 12px" }}
                  placeholder="Role title (e.g., ML Engineer)"
                  value={roleInput}
                  onChange={(e) => setRoleInput(e.target.value)}
                />
                <button type="button" onClick={handleSaveToTracker} className="btn btn-secondary btn-sm">
                  <BookmarkPlus size={15} /> Save to Kanban
                </button>
                <button
                  type="button"
                  onClick={handleTailorResume}
                  disabled={tailorLoading}
                  className="btn btn-primary btn-sm"
                >
                  {tailorLoading ? <Loader2 size={15} style={{ animation: "spin 1s linear infinite" }} /> : <Sparkles size={15} />}
                  Tailor Resume for This Job
                </button>
              </div>
              {savedNotice && (
                <p style={{ color: "var(--accent-green)", fontSize: "0.85rem", marginTop: "0.6rem" }}>
                  {savedNotice}
                </p>
              )}
            </div>

            {/* AI Tailoring Studio Results */}
            {tailorResult && (
              <div className="card" style={{ marginBottom: "1.5rem", borderColor: "rgba(139, 92, 246, 0.35)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem", marginBottom: "1rem" }}>
                  <div>
                    <h3 style={{ margin: 0, display: "flex", alignItems: "center", gap: "8px" }}>
                      <Sparkles size={18} style={{ color: "var(--accent-purple)" }} /> Tailoring Studio — Projected Score Simulator
                    </h3>
                    <p style={{ fontSize: "0.86rem", color: "var(--text-secondary)", marginTop: "4px" }}>
                      Current: <strong>{tailorResult.current_score}%</strong> → Projected:{" "}
                      <strong style={{ color: "var(--accent-green)" }}>
                        {tailorResult.projected_score}% ({tailorResult.score_lift >= 0 ? `+${tailorResult.score_lift}` : tailorResult.score_lift}%)
                      </strong>
                    </p>
                  </div>
                  <button type="button" onClick={handleExportTailored} className="btn btn-secondary btn-sm">
                    <Download size={14} /> Export Tailored Kit (.md)
                  </button>
                </div>

                <div style={{ padding: "0.9rem", borderRadius: "10px", background: "rgba(139, 92, 246, 0.08)", marginBottom: "1rem" }}>
                  <div style={{ fontSize: "0.78rem", color: "var(--accent-purple)", fontWeight: 600, marginBottom: "4px" }}>
                    Tailored ATS Executive Summary
                  </div>
                  <p style={{ color: "#e2e8f0", fontSize: "0.9rem" }}>{tailorResult.tailored_summary}</p>
                </div>

                <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
                  {tailorResult.bullet_rewrites.map((b, idx) => (
                    <div key={idx} style={{ padding: "0.85rem", borderRadius: "10px", background: "rgba(255,255,255,0.025)", border: "1px solid var(--border-color)" }}>
                      <div style={{ fontSize: "0.82rem", color: "var(--text-muted)", marginBottom: "4px" }}>
                        Before: {b.original}
                      </div>
                      <div style={{ fontSize: "0.9rem", color: "#f1f5f9" }}>
                        <strong style={{ color: "var(--accent-green)" }}>After (STAR): </strong>
                        {b.rewritten}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Skills Comparison */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1.5rem", marginBottom: "1.5rem" }}>
              <div className="card">
                <h3 style={{ marginBottom: "1rem", color: "var(--accent-green)" }}>
                  Matching Skills ({result.matching_skills.length})
                </h3>
                <div className="skills-container">
                  {result.matching_skills.map((s) => (
                    <span key={s} className="skill-tag matched">{s}</span>
                  ))}
                  {result.matching_skills.length === 0 && (
                    <p style={{ color: "var(--text-muted)" }}>No matching skills found</p>
                  )}
                </div>
              </div>

              <div className="card">
                <h3 style={{ marginBottom: "1rem", color: "var(--accent-red)" }}>
                  Missing Skills ({result.missing_skills.length})
                </h3>
                <div className="skills-container">
                  {result.missing_skills.map((s) => (
                    <span key={s} className="skill-tag missing">{s}</span>
                  ))}
                  {result.missing_skills.length === 0 && (
                    <p style={{ color: "var(--text-muted)" }}>No skill gaps detected</p>
                  )}
                </div>
              </div>
            </div>

            {/* SHAP Explainable AI (XAI) Feature Attribution Card */}
            {result.shap_explanation && result.shap_explanation.length > 0 && (
              <div className="card" style={{ marginBottom: "1.5rem" }}>
                <h3 style={{ marginBottom: "0.4rem" }}>
                  Explainable AI — SHAP Feature Attribution
                </h3>
                <p style={{ color: "var(--text-secondary)", marginBottom: "1rem", fontSize: "0.88rem" }}>
                  Additive Shapley contribution (<code style={{ color: "#a78bfa" }}>φᵢ</code>) showing how each skill pushes your match score up (
                  <span style={{ color: "#10b981" }}>+φᵢ</span>) or penalizes it (<span style={{ color: "#ef4444" }}>−φᵢ</span>) relative to the lexical + semantic base ({result.shap_base_value ?? 0}%):
                </p>

                <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
                  {result.shap_explanation.map((item) => {
                    const maxAbs = Math.max(
                      ...result.shap_explanation!.map((x) => Math.abs(x.shap_value)),
                      1
                    );
                    const widthPct = Math.min((Math.abs(item.shap_value) / maxAbs) * 100, 100);
                    const isPos = item.shap_value >= 0;

                    return (
                      <div
                        key={item.feature}
                        style={{
                          display: "grid",
                          gridTemplateColumns: "150px 1fr 75px",
                          alignItems: "center",
                          gap: "12px",
                          fontSize: "0.88rem",
                        }}
                      >
                        <span style={{ fontWeight: 600, color: "#f1f5f9" }}>{item.feature}</span>
                        <div
                          style={{
                            background: "rgba(255,255,255,0.05)",
                            borderRadius: "6px",
                            height: "14px",
                            overflow: "hidden",
                          }}
                          title={item.reason}
                        >
                          <div
                            style={{
                              width: `${widthPct}%`,
                              height: "100%",
                              borderRadius: "6px",
                              background: isPos
                                ? "linear-gradient(90deg, #059669, #10b981)"
                                : "linear-gradient(90deg, #dc2626, #ef4444)",
                            }}
                          />
                        </div>
                        <span
                          style={{
                            textAlign: "right",
                            fontFamily: "monospace",
                            fontWeight: 700,
                            color: isPos ? "#10b981" : "#ef4444",
                          }}
                        >
                          {isPos ? `+${item.shap_value}` : item.shap_value}%
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            <button
              onClick={() => {
                setResult(null);
                setTailorResult(null);
                setSavedNotice("");
                setError("");
                setJobDesc("");
                setJobUrl("");
                setJobTitleHint("");
              }}
              className="btn btn-secondary"
            >
              Try Another Job Description
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
