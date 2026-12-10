// 画面を撮る（screens.py から呼ぶ）。node screens.mjs <base> <out> </,/a>
// Playwright はアプリに入っているものを使う（hootl 側に node の依存を持たない）
import { createRequire } from "node:module";

const require = createRequire(`${process.cwd()}/package.json`);
let pw;
try { pw = require("@playwright/test"); } catch { pw = require("playwright"); }
const [base, out, routes] = process.argv.slice(2);
const browser = await pw.chromium.launch();
try {
  for (const [width, height, tag] of [[1280, 800, "pc"], [390, 844, "sp"]]) {
    const page = await browser.newPage({ viewport: { width, height } });
    for (const route of routes.split(",").filter(Boolean)) {
      await page.goto(base + route, { waitUntil: "networkidle" });
      const name = route === "/" ? "top" : route.slice(1).replaceAll("/", "_");
      await page.screenshot({ path: `${out}/${name}-${tag}.png`, fullPage: true });
    }
    await page.close();
  }
} finally {
  await browser.close();
}
