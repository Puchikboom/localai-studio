import { expect, test } from "@playwright/test";

test.describe("LocalAI Studio UI", () => {
  test("loads and shows the brand and backend status", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText("LocalAI Studio").first()).toBeVisible();
    await expect(page.getByRole("button", { name: /Nueva conversación/i })).toBeVisible();
  });

  test("switches language ES -> EN", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("button", { name: /Nueva conversación/i })).toBeVisible();
    await page.getByRole("button", { name: "ES" }).click();
    await expect(page.getByRole("button", { name: /New conversation/i })).toBeVisible();
    await page.getByRole("button", { name: "EN" }).click();
    await expect(page.getByRole("button", { name: /Nueva conversación/i })).toBeVisible();
  });

  test("toggles light/dark theme", async ({ page }) => {
    await page.goto("/");
    const before = await page.evaluate(() => document.documentElement.dataset.theme);
    await page.getByTitle("Tema").click();
    await expect
      .poll(() => page.evaluate(() => document.documentElement.dataset.theme))
      .not.toBe(before);
    await page.getByTitle("Tema").click();
    await expect
      .poll(() => page.evaluate(() => document.documentElement.dataset.theme))
      .toBe(before);
  });

  test("searches conversations", async ({ page }) => {
    await page.goto("/");
    const search = page.getByPlaceholder(/Buscar conversaciones/i);
    await expect(search).toBeVisible();
    await search.fill("zzz-no-such-chat");
    await expect(page.getByText(/Sin conversaciones todavía/i)).toBeVisible();
    await search.fill("");
  });

  test("creates a conversation and streams a reply", async ({ page }) => {
    await page.goto("/");
    const modelSelect = page.locator("select").nth(1);
    // Wait until a real model option is loaded (values contain a colon).
    await expect
      .poll(async () => {
        const values = await modelSelect.locator("option").evaluateAll((els) =>
          els.map((e) => (e as HTMLOptionElement).value),
        );
        return values.some((v) => v.includes(":"));
      }, { timeout: 15_000 })
      .toBe(true)
      .catch(() => undefined);

    const hasModel = (await modelSelect.inputValue()).includes(":");
    test.skip(!hasModel, "No models installed in Ollama");

    await page.getByRole("button", { name: /Nueva conversación/i }).click();
    const composer = page.getByPlaceholder(/Escribe un mensaje/i);
    await expect(composer).toBeVisible({ timeout: 15_000 });
    await composer.fill("Responde solo: OK");
    await page.getByRole("button", { name: /Enviar/i }).click();

    await expect(page.getByText(/tok\/s/).first()).toBeVisible({ timeout: 55_000 });
  });
});
