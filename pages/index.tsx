import { missions } from "../missions";
import { useState } from "react";
import { useRouter } from "next/router";
import Frame from "../components/Frame";
import { api, Play } from "../lib/api";

export default function Home() {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function start(missionId: string) {
    setBusy(true);
    try {
      const play = await api<Play>("", { missionId });
      await router.push("/play/" + play.playId);
    } catch {
      setBusy(false);
      setError("開始できませんでした。接続を確認して再試行してください。");
    }
  }
  return (
    <Frame title="任務選択">
      <h1>任務選択</h1>
      {Object.entries(missions).map(([id, mission]) => (
        <article className="brief" key={id}>
          <small>MISSION CONTROL　/　{id}</small>
          <h2>{mission.title}</h2>
          <p>{mission.description}</p>
          <button
            onClick={() => start(id)}
            disabled={busy}
            aria-label={mission.title + "を開始する"}
          >
            任務を開始する →
          </button>
        </article>
      ))}
      {error && <p role="alert">{error}</p>}
    </Frame>
  );
}
