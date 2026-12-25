import { expect, test } from "@playwright/test";

for (const search of ["ls -a handover", "find handover -name '.*'"]) {
  test("夜勤の引き継ぎ先を調査して報告する " + search, async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: "夜勤の引き継ぎ先を調べるを開始する" }).click();
    const input = page.getByLabel("コマンド");
    async function enter(command: string): Promise<string> {
      await input.fill(command);
      const response = page.waitForResponse(r => r.url().endsWith("/commands"));
      await input.press("Enter");
      return (await (await response).json()).stdout;
    }
    expect(await enter("ls handover")).toBe("README.txt\n");
    expect(await enter("cat handover/README.txt")).toContain("ドット");
    const listing = await enter(search);
    expect(listing).toContain(".current-shift");
    const evidence = await enter("cat handover/.current-shift");
    expect(evidence).toContain("今夜の担当班: ");
    await page.getByLabel("今夜の担当班").fill(evidence.split(": ")[1].trim());
    await page.getByRole("button", { name: "報告する" }).click();
    const result = page.getByRole("status").filter({ hasText: "任務完了" });
    await expect(result).toContainText("ls -a handover");
    await expect(result).toContainText("find handover -name '.*'");
  });
}
