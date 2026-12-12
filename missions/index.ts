export const missions = {
  "01": {
    title: "初出勤",
    task: "勤務情報の報告",
    description:
      "当番表を更新します。端末で現在のアカウントと、勤務開始時の作業ディレクトリを確認して報告してください。",
    hints: [
      "誰として、どこで作業しているかを別々に調べよう。",
      "whoami でアカウント名を確認しよう。",
      "勤務開始時の場所で pwd を実行しよう。",
    ],
  },
  "02": {
    title: "引き継ぎ調査",
    task: "監視対象サービスの特定",
    description:
      "前の担当者がホームディレクトリに引き継ぎ資料を残しました。今日の監視対象サービス名を調べて報告してください。",
    hints: [
      "ホームにある引き継ぎ用のディレクトリを探そう。",
      "ls で一覧を確認し、cd で移動できる。",
      "handover 内の README.txt を cat で読もう。",
    ],
  },
};
export type MissionId = keyof typeof missions;
