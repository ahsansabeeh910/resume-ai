"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { FileText, Target, MessageCircle, BarChart3, Kanban } from "lucide-react";

export default function Navbar() {
  const pathname = usePathname();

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
    </nav>
  );
}
