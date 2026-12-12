import { test, expect } from "@playwright/test";

test("開始位置を調べ、移動後に復元・訂正して報告する", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "任務を開始する" }).click();
  const command = page.getByLabel("コマンド");
  for (const line of ["whoami", "pwd", "cd /"]) {
    await command.fill(line);
    const result = page.waitForResponse((r) => r.url().endsWith("/commands"));
    await command.press("Enter");
    expect((await (await result).json()).exitCode).toBe(0);
  }
  await expect(page.locator("dd code")).toHaveText("/");
  await page.getByLabel("アカウント名").fill("trainee");
  await page.reload();
  await expect(page.getByLabel("アカウント名")).toHaveValue("trainee");
  await expect(page.locator("dd code")).toHaveText("/");
  await page.getByLabel("開始時の絶対パス").fill("~");
  await page.getByRole("button", { name: "報告する" }).click();
  await expect(
    page.getByText("絶対パス（/ から始まる形）で入力してください"),
  ).toBeVisible();
  await page.getByRole("button", { name: "次のヒントを開く" }).click();
  await expect(
    page.getByText("誰として、どこで作業しているかを別々に調べよう。"),
  ).toBeVisible();
  await page.getByLabel("開始時の絶対パス").fill("/home/trainee/");
  await page.getByRole("button", { name: "報告する" }).click();
  await expect(page.getByText("任務完了")).toBeVisible();
  const oldUrl = page.url();
  await page.reload();
  await expect(page.getByText("任務完了")).toBeVisible();
  await page.getByRole("button", { name: "再挑戦する" }).click();
  await expect(page).not.toHaveURL(oldUrl);
  await expect(page.getByLabel("アカウント名")).toHaveValue("");
});
