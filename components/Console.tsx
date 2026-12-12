import { useEffect, useRef, useState } from "react";
import { Terminal } from "@xterm/xterm";
import { FitAddon } from "@xterm/addon-fit";
import type { CommandResult } from "../lib/api";

export default function Console({
  prompt,
  disabled,
  execute,
}: {
  prompt: string;
  disabled: boolean;
  execute: (line: string) => Promise<CommandResult | undefined>;
}) {
  const host = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const terminal = useRef<Terminal | null>(null);
  const [line, setLine] = useState("");
  const history = useRef<string[]>([]);
  const cursor = useRef(0);
  useEffect(() => {
    const node = host.current!;
    const term = new Terminal({
      convertEol: true,
      disableStdin: true,
      fontSize: 14,
      theme: { background: "#101a20", foreground: "#d1e0df" },
    });
    const fit = new FitAddon();
    term.loadAddon(fit);
    term.open(node);
    fit.fit();
    terminal.current = term;
    const observer = new ResizeObserver(() => fit.fit());
    observer.observe(node);
    return () => {
      observer.disconnect();
      term.dispose();
      terminal.current = null;
    };
  }, []);
  return (
    <section className="panel console">
      <h2>Terminal</h2>
      <div
        className="output"
        ref={host}
        onClick={() => inputRef.current?.focus()}
      />
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          if (disabled || !line.length) return;
          const input = line;
          setLine("");
          history.current.push(input);
          cursor.current = history.current.length;
          terminal.current?.writeln(prompt + " " + input);
          const result = await execute(input);
          if (result) terminal.current?.write(result.stdout + result.stderr);
        }}
      >
        <label>
          <code>{prompt}</code>
          <input
            ref={inputRef}
            aria-label="コマンド"
            autoComplete="off"
            spellCheck={false}
            value={line}
            readOnly={disabled}
            onChange={(e) => setLine(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "ArrowUp" || e.key === "ArrowDown") {
                e.preventDefault();
                cursor.current = Math.max(
                  0,
                  Math.min(
                    history.current.length,
                    cursor.current + (e.key === "ArrowUp" ? -1 : 1),
                  ),
                );
                setLine(history.current[cursor.current] ?? "");
              }
              if (e.ctrlKey && e.key === "l") {
                e.preventDefault();
                terminal.current?.reset();
              }
              if (
                e.ctrlKey &&
                e.key === "c" &&
                !disabled &&
                e.currentTarget.selectionStart === e.currentTarget.selectionEnd
              ) {
                e.preventDefault();
                terminal.current?.writeln(prompt + " " + line + "^C");
                setLine("");
              }
            }}
          />
        </label>
        <button aria-label="実行" disabled={disabled}>
          ↵
        </button>
      </form>
    </section>
  );
}
