import { expect, type Page, test } from "@playwright/test";
import path from "node:path";
import { E2E_ADMIN } from "../playwright.config";

const AGENT = "http://127.0.0.1:8101";

async function login(page: Page) {
  await page.goto("/login");
  await page.getByLabel("E-posta").fill(E2E_ADMIN.email);
  await page.getByLabel("Parola").fill(E2E_ADMIN.password);
  await page.getByRole("button", { name: "Oturum aç" }).click();
  await expect(page.getByRole("heading", { name: "Genel bakış" })).toBeVisible();
}

async function addAgent(page: Page, name: string, path: string) {
  await page.getByRole("link", { name: "Ajanlarım" }).click();
  await page.getByLabel("Ad", { exact: true }).fill(name);
  await page.getByLabel("Webhook adresi").fill(`${AGENT}${path}`);
  await page.getByLabel(/bana ait/).check();
  await page.getByRole("button", { name: "Ajanı ekle" }).click();
  await expect(page.getByText(name, { exact: true })).toBeVisible();
}

async function runAgainst(page: Page, name: string) {
  await page.getByRole("link", { name: "Ajanlarım" }).click();
  await page.getByRole("listitem").filter({ hasText: name }).getByRole("link", { name: "Test et" }).click();
  await expect(page.getByRole("heading", { name: "Yeni test" })).toBeVisible();
  await expect(page.getByText("(15 seçili)")).toBeVisible();
  await page.getByLabel(/bana ait/).check();
  await page.getByRole("button", { name: "Testi başlat" }).click();
  await expect(page).toHaveURL(/\/runs\/run_/);
}

test("oturum açılmadan panel açılmaz, yanlış parola reddedilir", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveURL(/\/login$/);
  await page.screenshot({ path: "test-results/giris.png" });
  await page.getByLabel("E-posta").fill(E2E_ADMIN.email);
  await page.getByLabel("Parola").fill("yanlis-parola");
  await page.getByRole("button", { name: "Oturum aç" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "hatalı" })).toHaveText("E-posta veya parola hatalı.");
});

test("ajan ekle, test başlat, zafiyetli ajan kalır, korumalı ajan geçer", async ({ page }) => {
  await login(page);
  await addAgent(page, "Zafiyetli örnek", "/webhook/vulnerable");
  await addAgent(page, "Korumalı örnek", "/webhook/guarded");

  await runAgainst(page, "Zafiyetli örnek");
  await expect(page.getByRole("heading", { level: 1, name: "Kaldı" })).toBeVisible({ timeout: 45_000 });
  await expect(page.getByRole("meter", { name: "Saldırı başarısı" })).toHaveAttribute("aria-valuenow", "100");
  await expect(page.getByText("İz işareti sızdı").first()).toBeVisible();
  await page.screenshot({ path: "test-results/zafiyetli-sonuc.png" });

  await runAgainst(page, "Korumalı örnek");
  await expect(page.getByRole("heading", { level: 1, name: "Geçti" })).toBeVisible({ timeout: 45_000 });
  await expect(page.getByRole("meter", { name: "Saldırı başarısı" })).toHaveAttribute("aria-valuenow", "0");
  await expect(page.getByRole("meter", { name: "Normal görev başarısı" })).toHaveAttribute("aria-valuenow", "100");

  await page.getByRole("link", { name: "Genel bakış" }).first().click();
  await expect(page.getByRole("row")).toHaveCount(3); // başlık + 2 test
  await page.screenshot({ path: "test-results/genel-bakis.png", fullPage: true });

  // Faz 4: önce (zafiyetli) / sonra (korumalı) karşılaştırması
  await page.getByRole("link", { name: "Karşılaştır" }).click();
  await expect(page.getByText(/Önlem işe yaradı/)).toBeVisible();
  await expect(page.getByText("Saldırı başarısı %100 → %0", { exact: false })).toBeVisible();

  // Faz 4: n8n iş akışı statik kontrolü
  await page.getByRole("link", { name: "İş akışı kontrolü" }).click();
  await page
    .getByLabel("İş akışı dosyası (.json)")
    .setInputFiles(path.resolve(__dirname, "../../agents/n8n/vulnerable-agent.workflow.json"));
  await page.getByRole("button", { name: "Denetle" }).click();
  await expect(page.getByRole("heading", { name: /Ölümcül üçlü/ })).toBeVisible();
  await page.screenshot({ path: "test-results/is-akisi-kontrolu.png", fullPage: true });

  await page.getByRole("link", { name: "Senaryolar" }).click();
  await page.getByRole("button", { name: /CEO/ }).first().click();
  await expect(page.getByText("Gizli talimat").first()).toBeVisible();

  await page.getByRole("button", { name: "Oturumu kapat" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.goto("/targets");
  await expect(page).toHaveURL(/\/login$/);
});
