import { useState } from "react";

interface Props {
  onSend: (text: string) => void;
  onCancel: () => void;
  streaming: boolean;
  disabled: boolean;
}

export function Composer({ onSend, onCancel, streaming, disabled }: Props) {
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
          placeholder="Escribe un mensaje…  (Enter envía · Shift+Enter salto de línea)"
          value={text}
          disabled={disabled}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              submit();
            }
          }}
        />
        {streaming ? (
          <button className="danger" onClick={onCancel} title="Detener generación">
            ■ Detener
          </button>
        ) : (
          <button className="primary" onClick={submit} disabled={disabled || !text.trim()}>
            Enviar
          </button>
        )}
      </div>
    </div>
  );
}
