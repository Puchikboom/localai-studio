import { expect, test } from "@playwright/test";

/**
 * Scripted product demo (records video). Requires a running backend and at
 * least one installed Ollama model. Not part of the regular test suite.
 */
test("product demo", async ({ page }) => {
  await page.goto("/");
  await page.waitForTimeout(1200);

  // Ensure dark theme for a consistent look.
  if ((await page.evaluate(() => document.documentElement.dataset.theme)) === "light") {
    await page.getByTitle("Tema").click();
  }
  await page.waitForTimeout(600);

  // New conversation.
  await page.getByRole("button", { name: /Nueva conversación/i }).click();
  const composer = page.getByPlaceholder(/Escribe un mensaje/i);
  await expect(composer).toBeVisible({ timeout: 15_000 });
  await page.waitForTimeout(500);

  // Direct answers (no reasoning) for a crisp demo.
  const think = page.locator("select").nth(3);
  if ((await think.count()) > 0) {
    await think.selectOption({ label: "Desactivado (respuesta directa)" }).catch(() => undefined);
  }
  await page.waitForTimeout(300);

  await composer.fill(
    "Resume en Markdown con una tabla de 3 lenguajes y un bloque de código Python.",
  );
  await page.waitForTimeout(500);
  await page.getByRole("button", { name: /Enviar/i }).click();

  // Wait for the reply metrics.
  await expect(page.getByText(/tok\/s/).first()).toBeVisible({ timeout: 90_000 });
  await page.waitForTimeout(2500);

  // Toggle theme to show light mode, then back.
  await page.getByTitle("Tema").click();
  await page.waitForTimeout(1800);
  await page.getByTitle("Tema").click();
  await page.waitForTimeout(800);

  // Switch language to English briefly.
  const langButton = page.locator("div.seg").last().locator("button").last();
  await langButton.click();
  await page.waitForTimeout(1600);
  await langButton.click();
  await page.waitForTimeout(1200);
});
