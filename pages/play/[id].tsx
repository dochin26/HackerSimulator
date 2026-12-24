import { missions } from "../../missions";
import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useRouter } from "next/router";
import Frame from "../../components/Frame";
import {
  api,
  Play,
  MissingPlay,
  CommandResult,
  ReportResult,
} from "../../lib/api";

const Console = dynamic(() => import("../../components/Console"), {
  ssr: false,
});

export default function PlayPage() {
  const id = useRouter().query.id;
  return typeof id === "string" ? (
    <Mission key={id} id={id} />
  ) : (
    <Frame title="任務">
      <p>読み込み中…</p>
    </Frame>
  );
}
function Mission({ id }: { id: string }) {
  const router = useRouter();
  const path = "/" + encodeURIComponent(id);
  const draftKey = "report:" + id;
  const [play, setPlay] = useState<Play>();
  const [values, setValues] = useState<Record<string, string>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [feedback, setFeedback] = useState<string[]>([]);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [generation, setGeneration] = useState(0);
  const [hintCount, setHintCount] = useState(0);
  function handleError(err: unknown) {
    if (err instanceof MissingPlay) {
      localStorage.removeItem(draftKey);
      setPlay(undefined);
      setNotice("プレイが見つかりません。任務を開始し直してください。");
    } else setNotice("通信に失敗しました。接続を確認して再試行してください。");
  }
  useEffect(() => {
    let active = true;
    api<Play>(path)
      .then((p) => {
        if (!active) return;
        setPlay(p);
        if (p.status === "COMPLETED") localStorage.removeItem(draftKey);
        else {
          try {
            setValues(JSON.parse(localStorage.getItem(draftKey) || "{}") || {});
          } catch {
            localStorage.removeItem(draftKey);
          }
        }
      })
      .catch((err) => {
        if (active) handleError(err);
      });
    return () => {
      active = false;
    };
  }, [path, draftKey]);
  async function act<T>(work: () => Promise<T>) {
    setBusy(true);
    setNotice("");
    try {
      return await work();
    } catch (err) {
      handleError(err);
    } finally {
      setBusy(false);
    }
  }
  if (!play)
    return (
      <Frame title="任務">
        <article className="brief">
          <p>{notice || "任務を読み込み中…"}</p>
          {notice && <Link href="/">任務選択へ</Link>}
        </article>
      </Frame>
    );
  const mission = missions[play.missionId];
  const { hints } = mission;
  const completed = play.status === "COMPLETED";
  return (
    <Frame title={mission.title}>
      <small>MISSION CONTROL　/　{play.missionId}</small>
      <h1>{mission.title}</h1>
      {notice && <p role="alert">{notice}</p>}
      <div className="workspace">
        <section className="panel">
          <h2>Mission Control</h2>
          <h3>{mission.task}</h3>
          <p>{mission.description}</p>
          {completed ? (
            <div role="status">
              <h3>任務完了</h3>
              <p>{play.explanation}</p>
              {"debrief" in mission && <p>{mission.debrief}</p>}
            </div>
          ) : (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void act(async () => {
                  const answers = Object.fromEntries(
                    play.fields.map((f) => [f.key, values[f.key] || ""]),
                  );
                  const r = await api<ReportResult>(path + "/reports", answers);
                  setErrors("fieldErrors" in r ? r.fieldErrors : {});
                  setFeedback("feedback" in r ? r.feedback : []);
                  if (r.status === "COMPLETED") {
                    localStorage.removeItem(draftKey);
                    setPlay({
                      ...play,
                      status: "COMPLETED",
                      explanation: r.explanation,
                    });
                  }
                });
              }}
            >
              {play.fields.map((f) => (
                <label key={f.key}>
                  {f.label}
                  <input
                    disabled={busy}
                    value={values[f.key] || ""}
                    onChange={(e) => {
                      const next = { ...values, [f.key]: e.target.value };
                      setValues(next);
                      localStorage.setItem(draftKey, JSON.stringify(next));
                    }}
                  />
                  {errors[f.key] && <em>{errors[f.key]}</em>}
                </label>
              ))}
              {feedback.length > 0 && (
                <ul role="status">
                  {feedback.map((message) => (
                    <li key={message}>{message}</li>
                  ))}
                </ul>
              )}
              <button disabled={busy}>
                {play.fields.length ? "報告する" : "修正結果を確認する"}
              </button>
            </form>
          )}
        </section>
        <Console
          key={generation}
          prompt={play.prompt}
          disabled={busy || completed}
          execute={(line) =>
            act(async () => {
              const result = await api<CommandResult>(path + "/commands", {
                input: line,
              });
              setPlay({ ...play, prompt: result.prompt, cwd: result.cwd });
              return result;
            })
          }
        />
        <aside className="panel">
          <h2>System Monitor</h2>
          <dl>
            <dt>環境</dt>
            <dd>Ubuntu · 疑似Linux</dd>
            <dt>現在位置</dt>
            <dd>
              <code>{play.cwd}</code>
            </dd>
          </dl>
          <h3>ヒント</h3>
          {hints.slice(0, hintCount).map((h) => (
            <p key={h}>{h}</p>
          ))}
          {hintCount < hints.length && (
            <button
              className="secondary"
              onClick={() => setHintCount(hintCount + 1)}
            >
              次のヒントを開く
            </button>
          )}
        </aside>
      </div>
      <footer>
        <Link href="/">任務選択へ</Link>
        <button
          className="secondary"
          disabled={busy}
          onClick={() =>
            void act(async () => {
              const fresh = await api<Play>(path + "/reset", {});
              localStorage.removeItem(draftKey);
              if (fresh.playId !== id) {
                await router.push("/play/" + fresh.playId);
                return;
              }
              setPlay(fresh);
              setValues({});
              setErrors({});
              setFeedback([]);
              setHintCount(0);
              setGeneration(generation + 1);
            })
          }
        >
          {completed ? "再挑戦する" : "リセット"}
        </button>
      </footer>
    </Frame>
  );
}
