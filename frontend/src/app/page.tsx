"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import {
  FileText, Target, MessageCircle, BarChart3, Kanban, Sparkles, ArrowRight,
} from "lucide-react";

const features = [
  {
    icon: <FileText size={24} />,
    title: "ATS X-Ray & Resume Analyzer",
    description: "Upload PDF or DOCX resumes for instant NLP extraction, action-verb & metrics audits, and raw ATS plain-text preview.",
    color: "purple",
    href: "/analyze",
  },
  {
    icon: <Target size={24} />,
    title: "3-Signal Job Match & SHAP XAI",
    description: "Import live job URLs, compare lexical + semantic + skill alignment, inspect SHAP feature bars, and tailor bullets in one click.",
    color: "blue",
    href: "/job-match",
  },
  {
    icon: <Kanban size={24} />,
    title: "Application Kanban Tracker",
    description: "Save matched roles straight to your personal board and track every application from Saved to Interview and Offer.",
    color: "pink",
    href: "/tracker",
  },
  {
    icon: <MessageCircle size={24} />,
    title: "AI Coach & Mock Interviewer",
    description: "Practice with a 4-axis STAR scored mock interviewer (with voice dictation), cover letter writer, and privacy PII masking.",
    color: "cyan",
    href: "/chat",
  },
  {
    icon: <BarChart3 size={24} />,
    title: "Personal Analytics Dashboard",
    description: "Explore your extracted skills distribution, predicted career track, and resume completeness score in real time.",
    color: "green",
    href: "/dashboard",
  },
];

const container = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: { staggerChildren: 0.08 },
  },
};

const item = {
  hidden: { opacity: 0, y: 18 },
  show: { opacity: 1, y: 0, transition: { duration: 0.45 } },
};

export default function Home() {
  return (
    <div className="page-content">
      <section className="hero">
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <div className="hero-badge">
            <Sparkles size={14} />
            Explainable ATS · Semantic Job Matching · AI Career Copilot
          </div>
          <h1>
            Smart Resume<br />
            <span className="gradient-text">Analyzer & Career AI</span>
          </h1>
          <p>
            Parse PDF or DOCX resumes with ATS X-Ray diagnostics, match against live job URLs
            with SHAP explainability, tailor bullets, track applications, and ace scored mock interviews.
          </p>
          <div className="hero-buttons">
            <Link href="/analyze" className="btn btn-primary">
              Analyze Resume
              <ArrowRight size={18} />
            </Link>
            <Link href="/job-match" className="btn btn-secondary">
              <Target size={18} />
              Match a Job URL
            </Link>
            <Link href="/chat" className="btn btn-secondary">
              <MessageCircle size={18} />
              Mock Interview & Chat
            </Link>
          </div>
        </motion.div>
      </section>

      <motion.div
        className="features-grid"
        variants={container}
        initial="hidden"
        animate="show"
      >
        {features.map((feature) => (
          <motion.div key={feature.title} variants={item}>
            <Link href={feature.href} style={{ textDecoration: "none", color: "inherit" }}>
              <div className="card" style={{ height: "100%" }}>
                <div className={`card-icon ${feature.color}`}>
                  {feature.icon}
                </div>
                <h3>{feature.title}</h3>
                <p>{feature.description}</p>
              </div>
            </Link>
          </motion.div>
        ))}
      </motion.div>
    </div>
  );
}
