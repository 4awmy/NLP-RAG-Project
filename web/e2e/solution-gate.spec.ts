import { expect, test } from "@playwright/test";

test("solution gate offers hint and full solution", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("textbox", { name: "Your question" }).fill("Give me the full solution for reversing a linked list.");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByRole("region", { name: "Solution gate" })).toBeVisible();
  await expect(page.getByRole("button", { name: "💡 Hint first" })).toBeVisible();
  await expect(page.getByRole("button", { name: "📄 Full solution" })).toBeVisible();
});
