"use client";

import { useState, useRef, useEffect, useSyncExternalStore } from "react";
import { motion } from "framer-motion";
import {
  Send, Upload, Sparkles, Mic, MicOff, FileText, Compass, Wrench, Award, Shield, CheckCircle, Loader2,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import Link from "next/link";
import {
  getResumeSession,
  getServerResumeSession,
  subscribeToResumeSession,
} from "@/lib/resume-session";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Message {
  role: "user" | "assistant";
  message: string;
}

interface InterviewQuestionItem {
  id: number;
  topic: string;
  category: string;
  question: string;
}

interface InterviewEval {
  overall_score: number;
  rubric: {
    technical_depth: number;
    quantification: number;
    star_clarity: number;
    role_alignment: number;
  };
  verdict: string;
  strengths: string[];
  improvements: string[];
  star_detected: Record<string, boolean>;
}

const QUICK_PROMPTS = [
  { label: "Diagnostic & Score Audit", prompt: "Analyze my resume score and give me top actionable improvements.", icon: <Award size={14} /> },
  { label: "Rewrite Bullets (STAR)", prompt: "Perform an ATS audit and rewrite my resume bullets using the STAR method with action verbs.", icon: <Wrench size={14} /> },
  { label: "5-Question Mock Prep", prompt: "Conduct a 5-question technical and project mock interview based on my extracted skills.", icon: <Mic size={14} /> },
  { label: "Generate Cover Letter", prompt: "Write a tailored cover letter and ATS executive summary for my resume.", icon: <FileText size={14} /> },
  { label: "30-60-90 Day Roadmap", prompt: "Create a 30-60-90 day learning roadmap for my recommended skills.", icon: <Compass size={14} /> },
  { label: "Best Job Roles", prompt: "What job roles and career tracks am I best suited for based on my skills?", icon: <Sparkles size={14} /> },
];

export default function ChatPage() {
  const [mode, setMode] = useState<"chat" | "interview">("chat");
  const [maskPii, setMaskPii] = useState(true);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Mock Interview state
  const [questions, setQuestions] = useState<InterviewQuestionItem[]>([]);
  const [activeQIndex, setActiveQIndex] = useState(0);
  const [answerText, setAnswerText] = useState("");
  const [evalResult, setEvalResult] = useState<InterviewEval | null>(null);
  const [interviewLoading, setInterviewLoading] = useState(false);
  const [isRecording, setIsRecording] = useState(false);

  const resumeSession = useSyncExternalStore(
    subscribeToResumeSession,
    getResumeSession,
    getServerResumeSession,
  );
  const resumeId = resumeSession?.id ?? null;
  const resumeToken = resumeSession?.token ?? null;

  useEffect(() => {
    if (!resumeId || !resumeToken) return;

    fetch(`${API}/api/chat/history/${resumeId}`, {
      headers: { "X-Resume-Token": resumeToken },
    })
      .then((res) => res.json())
      .then((data) => {
        if (Array.isArray(data) && data.length > 0) {
          setMessages(data);
        } else {
          setMessages([
            {
              role: "assistant",
              message:
                "## Welcome to Your AI Career Coach\n\nI have access to your parsed resume profile and text. Toggle **Mask PII** to redact personal details before sending prompts, pick a quick action below, or switch to **Scored Mock Interview** mode for live 4-axis STAR evaluation.",
            },
          ]);
        }
      })
      .catch(() => {
        setMessages([
          {
            role: "assistant",
            message: "## Hello!\n\nUse the quick action buttons below or switch to Scored Mock Interview mode.",
          },
        ]);
      });
  }, [resumeId, resumeToken]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendPromptText = async (promptText: string) => {
    if (!promptText.trim() || loading) return;

    const userMessage = promptText.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", message: userMessage }]);
    setLoading(true);

    try {
      const res = await fetch(`${API}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: userMessage,
          resume_id: resumeId ? parseInt(resumeId) : null,
          resume_token: resumeToken,
          mask_pii: maskPii,
        }),
      });

      if (!res.ok) throw new Error("Chat failed");
      const data = await res.json();
      setMessages((prev) => [...prev, { role: "assistant", message: data.message }]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          message: "Could not process your message. Verify the backend server is running on port 8000.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const loadInterviewQuestions = async () => {
    if (!resumeId || !resumeToken) return;
    setInterviewLoading(true);
    setEvalResult(null);
    setAnswerText("");
    try {
      const res = await fetch(`${API}/api/interview/questions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          resume_id: parseInt(resumeId),
          resume_token: resumeToken,
        }),
      });
      if (!res.ok) throw new Error("Failed to load interview questions");
      const data = await res.json();
      setQuestions(data.questions || []);
      setActiveQIndex(0);
    } catch {
      setQuestions([]);
    } finally {
      setInterviewLoading(false);
    }
  };

  const handleSwitchMode = (nextMode: "chat" | "interview") => {
    setMode(nextMode);
    if (nextMode === "interview" && questions.length === 0) {
      loadInterviewQuestions();
    }
  };

  const handleEvaluateAnswer = async () => {
    const q = questions[activeQIndex];
    if (!q || !answerText.trim() || !resumeId || !resumeToken) return;
    setInterviewLoading(true);
    try {
      const res = await fetch(`${API}/api/interview/evaluate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          resume_id: parseInt(resumeId),
          resume_token: resumeToken,
          question: q.question,
          topic: q.topic,
          answer: answerText.trim(),
        }),
      });
      if (!res.ok) throw new Error("Evaluation failed");
      setEvalResult(await res.json());
    } finally {
      setInterviewLoading(false);
    }
  };

  const toggleVoiceDictation = () => {
    if (typeof window === "undefined") return;
    const SpeechRec =
      (window as unknown as { SpeechRecognition?: new () => SpeechRecognitionLike; webkitSpeechRecognition?: new () => SpeechRecognitionLike }).SpeechRecognition ||
      (window as unknown as { webkitSpeechRecognition?: new () => SpeechRecognitionLike }).webkitSpeechRecognition;

    if (!SpeechRec) {
      alert("Voice dictation requires Chrome or Edge Web Speech API support.");
      return;
    }

    if (isRecording) {
      setIsRecording(false);
      return;
    }

    const recognition = new SpeechRec();
    recognition.lang = "en-US";
    recognition.interimResults = false;
    recognition.onresult = (event: SpeechRecEvent) => {
      const transcript = event.results?.[0]?.[0]?.transcript || "";
      if (transcript) {
        setAnswerText((prev) => (prev ? `${prev} ${transcript}` : transcript));
      }
      setIsRecording(false);
    };
    recognition.onerror = () => setIsRecording(false);
    recognition.onend = () => setIsRecording(false);
    setIsRecording(true);
    recognition.start();
  };

  if (!resumeId || !resumeToken) {
    return (
      <div className="page-content" style={{ textAlign: "center", paddingTop: "4rem" }}>
        <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }}>
          <h2 className="section-title">Upload Your Resume First</h2>
          <p className="section-subtitle">
            Go to the Analyze page to upload your PDF or DOCX resume, then come back here for AI career coaching and mock interviews.
          </p>
          <Link href="/analyze" className="btn btn-primary" style={{ marginTop: "1rem" }}>
            <Upload size={18} />
            Upload Resume
          </Link>
        </motion.div>
      </div>
    );
  }

  const activeQuestion = questions[activeQIndex];

  return (
    <div className="page-content" style={{ paddingBottom: "1rem" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem", marginBottom: "1rem" }}>
        <div>
          <h1 className="section-title" style={{ fontSize: "1.6rem", marginBottom: "0.2rem" }}>
            AI Career Coach & Scored Mock Interviewer
          </h1>
          <p className="section-subtitle" style={{ marginBottom: 0 }}>
            Grounded in your uploaded resume with privacy controls and 4-axis STAR evaluation
          </p>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
          <label
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "6px",
              fontSize: "0.82rem",
              padding: "7px 12px",
              borderRadius: "8px",
              background: maskPii ? "rgba(16, 185, 129, 0.14)" : "rgba(255,255,255,0.05)",
              border: `1px solid ${maskPii ? "rgba(16, 185, 129, 0.4)" : "var(--border-color)"}`,
              color: maskPii ? "#10b981" : "#cbd5e1",
              cursor: "pointer",
            }}
          >
            <input
              type="checkbox"
              checked={maskPii}
              onChange={(e) => setMaskPii(e.target.checked)}
              style={{ accentColor: "#10b981" }}
            />
            <Shield size={14} /> Mask PII
          </label>

          <button
            type="button"
            onClick={() => handleSwitchMode("chat")}
            className={mode === "chat" ? "btn btn-primary btn-sm" : "btn btn-secondary btn-sm"}
          >
            Career Chat
          </button>
          <button
            type="button"
            onClick={() => handleSwitchMode("interview")}
            className={mode === "interview" ? "btn btn-primary btn-sm" : "btn btn-secondary btn-sm"}
          >
            <Mic size={14} /> Scored Mock Interview
          </button>
        </div>
      </div>

      {mode === "chat" ? (
        <div className="chat-container">
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem", marginBottom: "0.75rem" }}>
            {QUICK_PROMPTS.map((item) => (
              <button
                key={item.label}
                onClick={() => sendPromptText(item.prompt)}
                disabled={loading}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "6px",
                  padding: "6px 12px",
                  borderRadius: "9999px",
                  fontSize: "0.8rem",
                  fontWeight: 500,
                  background: "rgba(139, 92, 246, 0.14)",
                  border: "1px solid rgba(139, 92, 246, 0.35)",
                  color: "#e2e8f0",
                  cursor: loading ? "not-allowed" : "pointer",
                }}
              >
                {item.icon}
                {item.label}
              </button>
            ))}
          </div>

          <div className="chat-messages">
            {messages.map((msg, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.25 }}
                className={`chat-bubble ${msg.role}`}
              >
                {msg.role === "user" ? (
                  <span>{msg.message}</span>
                ) : (
                  <ReactMarkdown>{msg.message}</ReactMarkdown>
                )}
              </motion.div>
            ))}

            {loading && (
              <div className="typing-indicator">
                <div className="typing-dot" />
                <div className="typing-dot" />
                <div className="typing-dot" />
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="chat-input-container">
            <input
              className="chat-input"
              placeholder="Ask for STAR bullet rewrites, cover letters, skill roadmaps, or role advice..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  sendPromptText(input);
                }
              }}
              disabled={loading}
            />
            <button
              className="btn btn-primary"
              onClick={() => sendPromptText(input)}
              disabled={loading || !input.trim()}
              style={{ padding: "12px 20px" }}
            >
              <Send size={18} />
            </button>
          </div>
        </div>
      ) : (
        <div>
          {/* Question Selector Strip */}
          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginBottom: "1rem" }}>
            {questions.map((q, idx) => (
              <button
                key={q.id}
                type="button"
                onClick={() => {
                  setActiveQIndex(idx);
                  setEvalResult(null);
                  setAnswerText("");
                }}
                className={idx === activeQIndex ? "btn btn-primary btn-sm" : "btn btn-secondary btn-sm"}
              >
                Q{idx + 1}: {q.topic}
              </button>
            ))}
          </div>

          {activeQuestion && (
            <div className="card" style={{ marginBottom: "1.25rem" }}>
              <div style={{ fontSize: "0.78rem", color: "var(--accent-cyan)", fontWeight: 600, marginBottom: "0.4rem" }}>
                {activeQuestion.category} · Topic: {activeQuestion.topic}
              </div>
              <h3 style={{ fontSize: "1.15rem", lineHeight: 1.5, marginBottom: "1rem" }}>
                {activeQuestion.question}
              </h3>

              <textarea
                className="textarea-field"
                style={{ minHeight: "140px", marginBottom: "0.75rem" }}
                placeholder="Type your STAR response here (Situation, Task, Action, Result with metrics) or click Voice Dictate..."
                value={answerText}
                onChange={(e) => setAnswerText(e.target.value)}
              />

              <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
                <button
                  type="button"
                  onClick={handleEvaluateAnswer}
                  disabled={interviewLoading || answerText.trim().length < 5}
                  className="btn btn-primary btn-sm"
                >
                  {interviewLoading ? <Loader2 size={15} style={{ animation: "spin 1s linear infinite" }} /> : <CheckCircle size={15} />}
                  Score My Answer (STAR Rubric)
                </button>
                <button
                  type="button"
                  onClick={toggleVoiceDictation}
                  className="btn btn-secondary btn-sm"
                >
                  {isRecording ? <MicOff size={15} style={{ color: "#ef4444" }} /> : <Mic size={15} />}
                  {isRecording ? "Listening..." : "Voice Dictate"}
                </button>
              </div>
            </div>
          )}

          {evalResult && (
            <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem", marginBottom: "1rem" }}>
                <div>
                  <h3 style={{ margin: 0 }}>Interview Scorecard: {evalResult.verdict}</h3>
                  <p style={{ fontSize: "0.84rem", color: "var(--text-secondary)", marginTop: "2px" }}>
                    STAR Phases Covered:{" "}
                    {Object.entries(evalResult.star_detected).map(([k, ok]) => (
                      <span
                        key={k}
                        style={{
                          marginRight: "8px",
                          color: ok ? "var(--accent-green)" : "var(--accent-orange)",
                          fontWeight: 600,
                        }}
                      >
                        {k.toUpperCase()} {ok ? "✓" : "✗"}
                      </span>
                    ))}
                  </p>
                </div>
                <div style={{ fontSize: "2rem", fontWeight: 800, color: evalResult.overall_score >= 75 ? "var(--accent-green)" : "var(--accent-purple)" }}>
                  {evalResult.overall_score}/100
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: "0.75rem", marginBottom: "1rem" }}>
                {Object.entries(evalResult.rubric).map(([axis, val]) => (
                  <div key={axis} style={{ padding: "0.75rem", borderRadius: "10px", background: "rgba(255,255,255,0.03)", border: "1px solid var(--border-color)" }}>
                    <div style={{ fontSize: "1.15rem", fontWeight: 700, color: "var(--accent-cyan)" }}>{val}/25</div>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-secondary)", textTransform: "capitalize" }}>
                      {axis.replace("_", " ")}
                    </div>
                  </div>
                ))}
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: "1rem" }}>
                <div>
                  <div style={{ fontWeight: 600, color: "var(--accent-green)", marginBottom: "0.35rem", fontSize: "0.88rem" }}>Strengths</div>
                  <ul style={{ paddingLeft: "1.1rem", color: "var(--text-secondary)", fontSize: "0.85rem", lineHeight: 1.6 }}>
                    {evalResult.strengths.map((s) => <li key={s}>{s}</li>)}
                  </ul>
                </div>
                <div>
                  <div style={{ fontWeight: 600, color: "var(--accent-orange)", marginBottom: "0.35rem", fontSize: "0.88rem" }}>How to Level Up</div>
                  <ul style={{ paddingLeft: "1.1rem", color: "var(--text-secondary)", fontSize: "0.85rem", lineHeight: 1.6 }}>
                    {evalResult.improvements.map((imp) => <li key={imp}>{imp}</li>)}
                  </ul>
                </div>
              </div>
            </motion.div>
          )}
        </div>
      )}
    </div>
  );
}

interface SpeechRecEvent {
  results?: { [index: number]: { [index: number]: { transcript?: string } } };
}

interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  onresult: ((event: SpeechRecEvent) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
  start: () => void;
}
