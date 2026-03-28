import { test, expect } from "@playwright/test";

test.describe("Search Flow", () => {
  test("search page loads", async ({ page }) => {
    await page.goto("/search");
    await expect(page.getByText("Search")).toBeVisible();
    await expect(page.getByPlaceholder(/address/i)).toBeVisible();
  });

  test("home page loads with dashboard", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText("KotMoKouran")).toBeVisible();
  });

  test("explorer page loads", async ({ page }) => {
    await page.goto("/explorer");
    await expect(page.getByText("Outage Explorer")).toBeVisible();
  });

  test("navigation tabs work", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("link", { name: "Search" }).click();
    await expect(page).toHaveURL("/search");

    await page.getByRole("link", { name: "Saved" }).click();
    await expect(page).toHaveURL("/saved");

    await page.getByRole("link", { name: "Explorer" }).click();
    await expect(page).toHaveURL("/explorer");
  });
});
