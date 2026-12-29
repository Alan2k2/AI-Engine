import { useState, useRef, useEffect } from "react";
import { Bot, Send, Sparkles } from "lucide-react";
import { api } from "../api/client";
import type { ChatMetricHighlight, EmployeeOverview } from "../types";

interface MessageItem {
  id: string;
  sender: "user" | "assistant";
  text: string;
  intent?: string;
  confidence?: number;
  highlights?: ChatMetricHighlight[];
}

interface Props {
  employeeId: string;
  employeeName: string;
  overview: EmployeeOverview | null;
  liveMode: boolean;
}

const DEFAULT_PROMPTS = [
  "Show attendance analysis",
  "Monthly productivity & daily trend",
  "What is the burnout risk?",
  "Predict next 30 days productivity",
  "Compare team performance",
  "Give coaching recommendations",
];

export function ChatSidebar({ employeeId, employeeName, overview, liveMode }: Props) {
  const [sessionId, setSessionId] = useState<string | undefined>(undefined);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [followups, setFollowups] = useState<string[]>(DEFAULT_PROMPTS);
  const [messages, setMessages] = useState<MessageItem[]>([
    {
      id: "welcome",
      sender: "assistant",
      text: "Hello! I am your Pure-Rust Workforce AI Assistant. Ask me about attendance, working hours, productivity scores, overdue tasks, burnout risk, 30-day forecasts, or team benchmarks.",
      intent: "overview",
      confidence: 1.0,
    },
  ]);

  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages]);

  const handleSend = async (promptText?: string) => {
    const text = (promptText ?? input).trim();
    if (!text || sending) return;

    const userMsg: MessageItem = {
      id: `u_${Date.now()}`,
      sender: "user",
      text,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setSending(true);

    try {
      if (liveMode) {
        const res = await api.sendChat({
          session_id: sessionId,
          employee_id: employeeId,
          message: text,
        });
        setSessionId(res.session_id);
        setMessages((prev) => [
          ...prev,
          {
            id: `a_${Date.now()}`,
            sender: "assistant",
            text: res.reply,
            intent: res.detected_intent,
            confidence: res.confidence,
            highlights: res.highlights,
          },
        ]);
        if (res.suggested_followups.length > 0) {
          setFollowups(res.suggested_followups);
        }
      } else {
        // Preview response when Rust backend is not yet started
        const replyText = overview
          ? `[Preview Mode — Start Rust API for live neural inference]\n${employeeName}: Monthly Score ${overview.productivity.monthly_productivity_score}/100, Attendance ${overview.attendance.attendance_rate_pct}%, Present ${overview.attendance.present_days}/${overview.attendance.total_working_days} days, Overdue Tasks ${overview.productivity.overdue_tasks}, Burnout Risk ${overview.neural.burnout_risk_pct}%.`
          : "Start the Rust backend server (cargo run) to enable live neural chat.";
        setMessages((prev) => [
          ...prev,
          {
            id: `a_${Date.now()}`,
            sender: "assistant",
            text: replyText,
            intent: "preview",
            confidence: 0.99,
          },
        ]);
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err_${Date.now()}`,
          sender: "assistant",
          text: `Unable to reach Rust AI Engine: ${err instanceof Error ? err.message : "unknown error"}`,
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  return (
    <aside className="chat-pane">
      <div className="chat-header">
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <Bot size={20} color="#818cf8" />
          <div>
            <div style={{ fontWeight: 700, fontSize: 14 }}>AI Workforce Chat</div>
            <div style={{ fontSize: 11, color: "#94a3b8" }}>
              Context: {employeeName} • Pure-Rust IntentNet
            </div>
          </div>
        </div>
        <span className={`badge ${liveMode ? "good" : "warn"}`}>
          <Sparkles size={11} />
          {liveMode ? "Live Neural" : "Preview"}
        </span>
      </div>

      <div className="chat-messages" ref={scrollRef}>
        {messages.map((m) => (
          <div key={m.id} className={`chat-bubble ${m.sender}`}>
            {m.sender === "assistant" && m.intent && (
              <div style={{ marginBottom: 6, display: "flex", gap: 6, alignItems: "center" }}>
                <span className="badge neutral">
                  intent: {m.intent}
                  {typeof m.confidence === "number" ? ` (${Math.round(m.confidence * 100)}%)` : ""}
                </span>
              </div>
            )}
            <div>{m.text}</div>
            {m.highlights && m.highlights.length > 0 && (
              <div className="chat-highlights">
                {m.highlights.map((h, i) => (
                  <span key={i} className={`badge ${h.status}`}>
                    {h.label}: {h.value}
                  </span>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>

      <div className="chat-chips">
        {followups.map((q) => (
          <button key={q} className="chip" onClick={() => handleSend(q)} disabled={sending}>
            {q}
          </button>
        ))}
      </div>

      <form
        className="chat-input-bar"
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
      >
        <input
          type="text"
          placeholder={`Ask about ${employeeName} or team...`}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={sending}
        />
        <button className="btn btn-primary" type="submit" disabled={sending || !input.trim()}>
          <Send size={14} />
        </button>
      </form>
    </aside>
  );
}
