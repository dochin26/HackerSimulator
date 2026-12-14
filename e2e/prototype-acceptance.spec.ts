import { expect, test } from "@playwright/test";
import { missions } from "../missions";

test("任務選択に戻りながら、推奨順で3件を完了する", async ({ page }) => {
  await page.goto("/");
  // 調査操作は各任務の結合テストで検証する。ここでは任務間の移動と完了を確認する。
  const tasks = [
    {
      title: "初出勤",
      fields: { アカウント名: "trainee", 開始時の絶対パス: "/home/trainee" },
    },
    { title: "引き継ぎ調査", fields: { サービス名: "atlas-sync" } },
    { title: "ログ調査", fields: { "operation の値": "import" } },
  ] satisfies { title: string; fields: Record<string, string> }[];
  const headings = page.getByRole("heading", { level: 2 });
  for (const [index, task] of tasks.entries()) {
    await expect(headings.nth(index)).toHaveText(task.title);
  }
  for (const task of tasks) {
    await page.getByRole("button", { name: task.title + "を開始する" }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(
      task.title,
    );
    for (const [label, answer] of Object.entries(task.fields)) {
      await page.getByLabel(label).fill(answer);
    }
    await page.getByRole("button", { name: "報告する" }).click();
    await expect(page.getByText("任務完了")).toBeVisible();
    await page.getByRole("link", { name: "任務選択へ" }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(
      "任務選択",
    );
  }
});

test("進行中の任務をリセットし、初期状態のまま再読み込みできる", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "引き継ぎ調査を開始する" }).click();
  const command = page.getByLabel("コマンド");
  await command.fill("cd handover");
  await command.press("Enter");
  await expect(page.locator("dd code")).toHaveText("/home/trainee/handover");
  const prompt = page.locator(".console label code");
  const rows = page.locator(".output .xterm-rows");
  await expect(prompt).toHaveText("trainee@ops-lab:~/handover$");
  await expect(rows).toContainText(/cd\s+handover/);
  const url = page.url();
  const field = page.getByLabel("サービス名");
  await field.fill("調査中");
  const more = page.getByRole("button", { name: "次のヒントを開く" });
  for (const hint of missions["02"].hints) {
    await expect(page.getByText(hint, { exact: true })).toHaveCount(0);
    await more.click();
    await expect(page.getByText(hint, { exact: true })).toBeVisible();
  }
  await expect(more).toHaveCount(0);
  await page.getByRole("button", { name: "リセット" }).click();
  await expect(field).toHaveValue("");
  await expect(page).toHaveURL(url);
  await expect(page.locator("dd code")).toHaveText("/home/trainee");
  await expect(prompt).toHaveText("trainee@ops-lab:~$");
  await expect(rows).toBeVisible();
  await expect(rows).not.toContainText(/cd\s+handover/);
  await expect(more).toBeVisible();
  for (const hint of missions["02"].hints) {
    await expect(page.getByText(hint, { exact: true })).toHaveCount(0);
  }
  await page.reload();
  await expect(field).toHaveValue("");
  await expect(page.locator("dd code")).toHaveText("/home/trainee");
});
