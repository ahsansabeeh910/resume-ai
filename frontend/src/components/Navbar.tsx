"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { FileText, Target, MessageCircle, BarChart3, Kanban } from "lucide-react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Navbar() {
  const pathname = usePathname();
  const [apiState, setApiState] = useState<"idle" | "waking" | "ready">("idle");

  // Silently pre-warm the backend on first page load so Render wakes while user browses.
  useEffect(() => {
    let active = true;
    const slowTimer = window.setTimeout(() => {
      if (active) setApiState("waking");
    }, 1500);

    fetch(`${API}/health`, { method: "GET", cache: "no-store" })
      .then((res) => {
        if (active && res.ok) setApiState("ready");
      })
      .catch(() => {
        // Retry once quietly if cold start timed out on first hop
        window.setTimeout(() => {
          if (!active) return;
          fetch(`${API}/health`, { method: "GET", cache: "no-store" })
            .then((r) => {
              if (active && r.ok) setApiState("ready");
            })
            .catch(() => {});
        }, 4000);
      })
      .finally(() => {
        window.clearTimeout(slowTimer);
      });

    return () => {
      active = false;
      window.clearTimeout(slowTimer);
    };
  }, []);

  const links = [
    { href: "/analyze", label: "Analyze", icon: <FileText size={16} /> },
    { href: "/job-match", label: "Job Match", icon: <Target size={16} /> },
    { href: "/tracker", label: "Tracker", icon: <Kanban size={16} /> },
    { href: "/chat", label: "AI Coach", icon: <MessageCircle size={16} /> },
    { href: "/dashboard", label: "Dashboard", icon: <BarChart3 size={16} /> },
  ];

  return (
    <nav className="navbar">
      <Link href="/" className="navbar-brand">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M9 2H15L19 6V20C19 21.1 18.1 22 17 22H7C5.9 22 5 21.1 5 20V4C5 2.9 5.9 2 7 2H9Z" stroke="currentColor" strokeWidth="2" fill="none"/>
          <path d="M9 13H15M9 17H13M14 2V6H18" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
          <circle cx="18" cy="18" r="5" fill="url(#grad)" stroke="none"/>
          <path d="M16.5 18L17.5 19L19.5 17" stroke="white" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
          <defs>
            <linearGradient id="grad" x1="13" y1="13" x2="23" y2="23">
              <stop stopColor="#8b5cf6"/>
              <stop offset="1" stopColor="#3b82f6"/>
            </linearGradient>
          </defs>
        </svg>
        ResumeAI
      </Link>

      <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
        {apiState === "waking" && (
          <span
            title="Free backend container is waking from idle sleep (~25-40s)"
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "6px",
              fontSize: "0.75rem",
              padding: "4px 10px",
              borderRadius: "999px",
              background: "rgba(245, 158, 11, 0.14)",
              border: "1px solid rgba(245, 158, 11, 0.35)",
              color: "#fbbf24",
              whiteSpace: "nowrap",
            }}
          >
            <span
              style={{
                width: "7px",
                height: "7px",
                borderRadius: "50%",
                background: "#f59e0b",
              }}
            />
            Waking server...
          </span>
        )}
        {apiState === "ready" && (
          <span
            title="Backend API online"
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "6px",
              fontSize: "0.75rem",
              padding: "4px 10px",
              borderRadius: "999px",
              background: "rgba(16, 185, 129, 0.12)",
              border: "1px solid rgba(16, 185, 129, 0.3)",
              color: "#34d399",
              whiteSpace: "nowrap",
            }}
          >
            <span
              style={{
                width: "7px",
                height: "7px",
                borderRadius: "50%",
                background: "#10b981",
              }}
            />
            API Online
          </span>
        )}

        <ul className="navbar-links">
          {links.map((link) => (
            <li key={link.href}>
              <Link
                href={link.href}
                className={pathname === link.href ? "active" : ""}
              >
                {link.icon}
                {link.label}
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </nav>
  );
}
