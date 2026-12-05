export interface ResumeSession {
  id: string;
  token: string;
}

let cachedId: string | null = null;
let cachedToken: string | null = null;
let cachedSession: ResumeSession | null = null;

export const subscribeToResumeSession = (callback: () => void) => {
  if (typeof window === "undefined") return () => {};
  window.addEventListener("storage", callback);
  return () => window.removeEventListener("storage", callback);
};

export function getResumeSession(): ResumeSession | null {
  if (typeof window === "undefined") return null;

  const id = localStorage.getItem("resumeId");
  const token = localStorage.getItem("resumeToken");

  if (!id || !token) {
    cachedId = null;
    cachedToken = null;
    cachedSession = null;
    return null;
  }

  // Return the exact same cached object reference unless id or token changed
  // (React 19 useSyncExternalStore requires referentially stable getSnapshot output)
  if (id === cachedId && token === cachedToken && cachedSession !== null) {
    return cachedSession;
  }

  cachedId = id;
  cachedToken = token;
  cachedSession = { id, token };
  return cachedSession;
}

export function getServerResumeSession(): ResumeSession | null {
  return null;
}
