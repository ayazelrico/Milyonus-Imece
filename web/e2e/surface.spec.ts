import { expect, test } from "@playwright/test";

test("login, approval, and Kervan", async ({ page }) => {
  await page.goto("/");
  await page.getByPlaceholder("you@example.com").fill("e2e@example.com");
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByRole("button", { name: /Kervan/ })).toBeVisible();

  await page.getByRole("button", { name: "New chat" }).click();
  await expect.poll(async () => (await page.request.get("/v1/sessions")).ok()).toBeTruthy();
  const listed = await page.request.get("/v1/sessions");
  const rows = (await listed.json()) as { id: string; title: string | null }[];
  expect(rows.length).toBeGreaterThan(0);
  const sid = rows[0].id;

  const cookies = await page.context().cookies();
  const csrf = cookies.find((cookie) => cookie.name === "milyonus_csrf")?.value ?? "";
  const headers = { "x-csrf-token": csrf };

  const renamed = await page.request.patch(`/v1/sessions/${sid}`, {
    data: { title: "Approval thread" },
    headers,
  });
  expect(renamed.ok()).toBeTruthy();
  const seeded = await page.request.post("/v1/dev/seed-approval", {
    data: { session_id: sid, reason: "Please allow the send" },
    headers,
  });
  expect(seeded.ok()).toBeTruthy();

  await page.getByRole("button", { name: "New chat" }).click();
  await page.getByRole("button", { name: "Approval thread" }).click();
  const allow = page.getByRole("button", { name: "Allow", exact: true });
  await expect(allow).toBeVisible();
  await allow.click();
  await expect(allow).toHaveCount(0);

  await page.getByRole("button", { name: /Kervan/ }).click();
  await expect(page.getByText("An imece of 120 is gathered")).toBeVisible();
});
