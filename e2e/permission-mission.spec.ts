import { test, expect } from "@playwright/test";

test("修正した仮想ファイルを再読み込みしてから検算・完了する", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .getByRole("button", { name: "引き継ぎメモの権限修正を開始する" })
    .click();
  const check = page.getByRole("button", { name: "修正結果を確認する" });
  await check.click();
  await expect(page.getByText("その他の権限を確認してください")).toBeVisible();
  const input = page.getByLabel("コマンド");
  async function command(line: string) {
    await input.fill(line);
    const response = page.waitForResponse((r) => r.url().endsWith("/commands"));
    await input.press("Enter");
    return (await response).json();
  }
  expect((await command("chmod o= handover/shift.txt")).exitCode).toBe(0);
  await page.reload();
  expect((await command("ls -l handover/shift.txt")).stdout).toMatch(
    /^-rw-r----- /,
  );
  await check.click();
  await expect(page.getByText("任務完了")).toBeVisible();
  const oldUrl = page.url();
  await page.getByRole("button", { name: "再挑戦する" }).click();
  await expect(page).not.toHaveURL(oldUrl);
  await check.click();
  await expect(page.getByText("その他の権限を確認してください")).toBeVisible();
});
