import { expect, test } from "@playwright/test";

test("clarification panel accepts code or error details", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("textbox", { name: "Your question" }).fill("My code doesn't work");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByRole("region", { name: "Clarification" })).toBeVisible();
  await page.getByLabel("Code or error details").fill("int main() { return 0 }");
  await expect(
    page.getByRole("region", { name: "Clarification" }).getByRole("button", { name: "Send" }),
  ).toBeEnabled();
});
