import { expect, test } from "@playwright/test";

for (const usePipe of [false, true]) {
  test(
    usePipe ? "パイプでエラーを抽出して報告する" : "末尾20行を目視して報告する",
    async ({ page }) => {
      await page.goto("/");
      await page.getByRole("button", { name: "ログ調査を開始する" }).click();
      await expect(page).toHaveTitle("ログ調査 | Hacker Simulator");
      const field = page.getByLabel("operation の値");
      await field.fill("rotate");
      await page.getByRole("button", { name: "報告する" }).click();
      await expect(
        page.getByText("調査結果をもう一度確認してください"),
      ).toBeVisible();
      const command = page.getByLabel("コマンド");
      await command.fill(
        usePipe
          ? "tail -n 20 service.log | grep ERROR"
          : "tail -n 20 service.log",
      );
      const response = page.waitForResponse((r) =>
        r.url().endsWith("/commands"),
      );
      await command.press("Enter");
      const result = await (await response).json();
      expect(result.exitCode).toBe(0);
      const lines = result.stdout.trimEnd().split("\n") as string[];
      expect(lines).toHaveLength(usePipe ? 1 : 20);
      const errors = lines.filter((line) => line.includes(" ERROR "));
      expect(errors).toEqual(["09:00:12 ERROR atlas-sync operation=import"]);
      await field.fill(errors[0].split("operation=")[1]);
      await page.getByRole("button", { name: "報告する" }).click();
      await expect(page.getByText("任務完了")).toBeVisible();
      await expect(
        page.getByText("このログは1秒に1行なので", { exact: false }),
      ).toBeVisible();
    },
  );
}
