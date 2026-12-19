import { expect, test } from "@playwright/test";

test("review panel is available in TA mode", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("textbox", { name: "Your question" }).fill("Give me the full solution for reversing a linked list.");
  await page.getByRole("button", { name: "Send" }).click();
  await page.getByRole("button", { name: "📄 Full solution" }).click();
  await page.getByRole("button", { name: "TA" }).click();
  await expect(page.getByRole("region", { name: "Teaching assistant review" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Approve" })).toBeVisible();
  await page.getByRole("button", { name: "Edit" }).click();
  await expect(page.getByLabel("Edited answer")).toBeVisible();
});
