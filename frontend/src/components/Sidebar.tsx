import type { ConversationSummary } from "../types";

interface Props {
  chats: ConversationSummary[];
  activeId: number | null;
  healthOk: boolean;
  onSelect: (id: number) => void;
  onNew: () => void;
  onDelete: (id: number) => void;
  busy: boolean;
}

export function Sidebar({ chats, activeId, healthOk, onSelect, onNew, onDelete, busy }: Props) {
  return (
    <aside className="sidebar">
      <header>
        <div className="brand">
          <span className={`dot ${healthOk ? "" : "off"}`} title={healthOk ? "Ollama conectado" : "Ollama no disponible"} />
          LocalAI Studio
        </div>
        <button className="primary" style={{ width: "100%" }} onClick={onNew} disabled={busy}>
          + Nueva conversación
        </button>
      </header>
      <div className="chat-list">
        {chats.length === 0 && <p className="hint" style={{ padding: "8px 10px" }}>Sin conversaciones todavía.</p>}
        {chats.map((c) => (
          <div
            key={c.id}
            className={`chat-item ${c.id === activeId ? "active" : ""}`}
            onClick={() => onSelect(c.id)}
          >
            <div style={{ minWidth: 0 }}>
              <div className="title">{c.title}</div>
              <div className="meta">
                {c.model} · {c.message_count} msg
              </div>
            </div>
            <button
              className="ghost danger"
              title="Eliminar"
              onClick={(e) => {
                e.stopPropagation();
                onDelete(c.id);
              }}
            >
              ✕
            </button>
          </div>
        ))}
      </div>
    </aside>
  );
}
