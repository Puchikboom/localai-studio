import { useState } from "react";
import type { ConversationSummary } from "../types";
import { useI18n } from "../i18n";

interface Props {
  chats: ConversationSummary[];
  activeId: number | null;
  healthOk: boolean;
  search: string;
  onSearch: (q: string) => void;
  onSelect: (id: number) => void;
  onNew: () => void;
  onDelete: (id: number) => void;
  onRename: (id: number, title: string) => void;
  busy: boolean;
}

export function Sidebar({
  chats,
  activeId,
  healthOk,
  search,
  onSearch,
  onSelect,
  onNew,
  onDelete,
  onRename,
  busy,
}: Props) {
  const { t } = useI18n();
  const [editing, setEditing] = useState<number | null>(null);
  const [value, setValue] = useState("");

  function commit(id: number) {
    const title = value.trim();
    if (title) onRename(id, title);
    setEditing(null);
  }

  return (
    <aside className="sidebar">
      <header>
        <div className="brand">
          <span
            className={`dot ${healthOk ? "" : "off"}`}
            title={healthOk ? t("ollamaOk") : t("ollamaDown")}
          />
          {t("appName")}
        </div>
        <div className="tools">
          <button className="primary" style={{ flex: 1 }} onClick={onNew} disabled={busy}>
            + {t("newChat")}
          </button>
        </div>
        <input
          placeholder={t("search")}
          value={search}
          onChange={(e) => onSearch(e.target.value)}
        />
      </header>
      <div className="chat-list">
        {chats.length === 0 && (
          <p className="hint" style={{ padding: "8px 10px" }}>
            {t("noChats")}
          </p>
        )}
        {chats.map((c) => (
          <div
            key={c.id}
            className={`chat-item ${c.id === activeId ? "active" : ""}`}
            onClick={() => editing !== c.id && onSelect(c.id)}
          >
            {editing === c.id ? (
              <input
                autoFocus
                value={value}
                onChange={(e) => setValue(e.target.value)}
                onBlur={() => commit(c.id)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") commit(c.id);
                  if (e.key === "Escape") setEditing(null);
                }}
              />
            ) : (
              <div style={{ minWidth: 0, flex: 1 }}>
                <div className="title">{c.title}</div>
                <div className="meta">
                  {c.model} · {c.message_count} msg
                </div>
              </div>
            )}
            {editing !== c.id && (
              <>
                <button
                  className="ghost"
                  title={t("rename")}
                  onClick={(e) => {
                    e.stopPropagation();
                    setEditing(c.id);
                    setValue(c.title);
                  }}
                >
                  ✎
                </button>
                <button
                  className="ghost danger"
                  title={t("delete")}
                  onClick={(e) => {
                    e.stopPropagation();
                    onDelete(c.id);
                  }}
                >
                  ✕
                </button>
              </>
            )}
          </div>
        ))}
      </div>
    </aside>
  );
}
