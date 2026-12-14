import { expect, test, type Page } from "@playwright/test";

async function investigate(page: Page, input: string) {
  const command = page.getByLabel("コマンド");
  await command.fill(input);
  const response = page.waitForResponse((r) => r.url().endsWith("/commands"));
  await command.press("Enter");
  return (await response).json();
}

for (const direct of [false, true]) {
  test(
    direct
      ? "ホームから相対パスで調査する"
      : "引き継ぎ先に移動して調査を再開する",
    async ({ page }) => {
      await page.goto("/");
      await expect(page).toHaveTitle("任務選択 | Hacker Simulator");
      await page
        .getByRole("button", { name: "引き継ぎ調査を開始する" })
        .click();
      await expect(page).toHaveTitle("引き継ぎ調査 | Hacker Simulator");
      await expect(
        page.getByRole("heading", { name: "引き継ぎ調査" }),
      ).toBeVisible();
      await expect(page.getByText("MISSION CONTROL　/　02")).toBeVisible();
      const field = page.getByLabel("サービス名");
      if (!direct) {
        expect((await investigate(page, "ls")).stdout).toBe("handover\n");
        await investigate(page, "cd handover");
        expect((await investigate(page, "ls")).stdout).toBe(
          "README.txt\nshift.txt\n",
        );
        expect((await investigate(page, "cat README.txt")).stdout).toContain(
          "shift.txt",
        );
        expect((await investigate(page, "cat foo.txt")).stderr).toBe(
          "cat: foo.txt: No such file or directory\n",
        );
        await field.fill("調査中");
        await page.reload();
        await expect(field).toHaveValue("調査中");
        await expect(page.locator("dd code")).toHaveText(
          "/home/trainee/handover",
        );
        await page.getByRole("button", { name: "報告する" }).click();
        await expect(
          page.getByText("調査結果をもう一度確認してください"),
        ).toBeVisible();
      }
      const evidence = await investigate(
        page,
        direct ? "cat handover/shift.txt" : "cat shift.txt",
      );
      expect(evidence.stdout).toBe("本日の監視対象サービス: atlas-sync\n");
      await field.fill(evidence.stdout.split(": ")[1].trim());
      await page.getByRole("button", { name: "報告する" }).click();
      await expect(page.getByText("任務完了")).toBeVisible();
      await expect(
        page.getByText(
          "shift.txt に当日の監視対象サービスが記載されています。",
        ),
      ).toBeVisible();
    },
  );
}
