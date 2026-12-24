import type { MissionId } from "../missions";
export type Play = {
  missionId: MissionId;
  playId: string;
  status: "IN_PROGRESS" | "COMPLETED";
  cwd: string;
  prompt: string;
  fields: { key: string; label: string }[];
  explanation?: string;
};
export type CommandResult = {
  stdout: string;
  stderr: string;
  exitCode: number;
  prompt: string;
  cwd: string;
};

export class MissingPlay extends Error {}
export async function api<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(
    "/api/plays" + path,
    body === undefined
      ? { cache: "no-store" }
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        },
  );
  if (response.status === 404) throw new MissingPlay();
  if (!response.ok)
    throw new Error("通信に失敗しました。もう一度お試しください。");
  return response.json();
}

export type ReportResult =
  | { status: "COMPLETED"; explanation: string }
  | { status: "IN_PROGRESS"; fieldErrors: Record<string, string> }
  | { status: "IN_PROGRESS"; feedback: string[] };
