import { useState } from "react";
import { useRouter } from "next/router";
import Frame from "../components/Frame";
import { api, Play } from "../lib/api";

export default function Home() {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function start() {
    setBusy(true);
    try {
      const play = await api<Play>("", { missionId: "01" });
      await router.push("/play/" + play.playId);
    } catch {
      setBusy(false);
      setError("開始できませんでした。接続を確認して再試行してください。");
    }
  }
  return (
    <Frame>
      <article className="brief">
        <small>MISSION CONTROL　/　01</small>
        <h1>初出勤</h1>
        <p>
          セキュリティ運用チームでの最初の勤務です。当番表に登録するアカウントと作業場所を、端末で確認してください。
        </p>
        <button onClick={start} disabled={busy}>
          任務を開始する →
        </button>
        <p role="alert">{error}</p>
      </article>
    </Frame>
  );
}
