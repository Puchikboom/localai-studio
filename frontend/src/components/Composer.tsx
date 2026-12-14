import { useState } from "react";
import { useI18n } from "../i18n";

interface Props {
  onSend: (text: string) => void;
  onCancel: () => void;
  streaming: boolean;
  disabled: boolean;
}

export function Composer({ onSend, onCancel, streaming, disabled }: Props) {
  const { t } = useI18n();
  const [text, setText] = useState("");

  function submit() {
    const value = text.trim();
    if (!value || streaming) return;
    onSend(value);
    setText("");
  }

  return (
    <div className="composer">
      <div className="row">
        <textarea
          placeholder={t("composerPlaceholder")}
          value={text}
          disabled={disabled}
          rows={2}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              submit();
            }
          }}
        />
        {streaming ? (
          <button className="danger" onClick={onCancel}>
            ■ {t("stop")}
          </button>
        ) : (
          <button className="primary" onClick={submit} disabled={disabled || !text.trim()}>
            {t("send")}
          </button>
        )}
      </div>
    </div>
  );
}
