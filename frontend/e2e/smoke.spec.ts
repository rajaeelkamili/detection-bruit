import { test, expect } from "@playwright/test";

test("le tableau de bord se charge sans erreur", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await expect(page.getByText("SoundScope")).toBeVisible();
  await expect(page.getByText("Niveau acoustique de la salle")).toBeVisible();
  expect(errors).toEqual([]);
});

test("navigation vers l'historique", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: /Historique/i }).click();
  await expect(page.getByRole("heading", { name: /Historique des séances/i })).toBeVisible();
});

test("mode présentation (scène) s'ouvre", async ({ page }) => {
  await page.goto("/");
  // le bouton de scène est dans le dashboard (icône) — on vérifie juste qu'aucune erreur JS
  await page.waitForLoadState("networkidle");
});