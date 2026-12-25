const { chromium } = require("playwright");
const fs = require("node:fs"),
  assert = require("node:assert/strict");
const url = process.argv[2] || "http://localhost:3000/machine/";
(async () => {
  fs.mkdirSync("scratch", { recursive: true });
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM || "/usr/bin/chromium",
  });
  const page = await browser.newPage({
    viewport: { width: 1100, height: 820 },
  });
  const errors = [];
  page.on("pageerror", (e) => {
    console.log(e.message);
    errors.push(e.message);
  });
  const wait = (ms) => page.waitForTimeout(ms);
  const key = (code) => page.keyboard.press(code, { delay: 75 });
  const shot = (n) => page.screenshot({ path: "scratch/x86-" + n + ".png" });
  async function click(x, y) {
    const b = await page.locator("#screen").boundingBox();
    await page.mouse.dblclick(
      b.x + (b.width * x) / 640,
      b.y + (b.height * y) / 480,
      { delay: 60 },
    );
    await wait(1100);
  }
  async function windows() {
    await page.waitForFunction(
      () => typeof ready !== "undefined" && ready,
      null,
      { timeout: 25000 },
    );
    await wait(2600);
  }
  async function restart(mode) {
    await page.click("#machine");
    await page.check("input[value=" + mode + "]");
    await Promise.all([
      page.waitForURL("**/?mode=" + mode, { timeout: 13000 }),
      page.click("#restart"),
    ]);
  }
  async function verify() {
    const result = await page.evaluate(() => {
      const file = [...disk.files()].find((f) => f.name.endsWith("DEMO.TXT"));
      return file && new TextDecoder().decode(disk.read(file));
    });
    assert.equal(result, "hello world");
  }
  try {
    await page.goto(url);
    await page.waitForFunction(
      () => typeof loading !== "undefined" && !loading,
    );
    assert(
      await page.evaluate(() =>
        pc.wait_until_vga_screen_contains(/To start Windows/, {
          timeout_msec: 15000,
        }),
      ),
    );
    await wait(500);
    await page.keyboard.type("mem", { delay: 60 });
    await key("Enter");
    await wait(950);
    await shot("public-boot");
    assert(
      await page.evaluate(() =>
        pc.wait_until_vga_screen_contains(/total memory/i, {
          timeout_msec: 3000,
        }),
      ),
    );
    console.log("Public DOS image booted and MEM ran");
    const load = page.getByRole("button", { name: "Load Windows" });
    await load.waitFor();
    const transfer = await page.evaluateHandle(() => {
      const data = new DataTransfer();
      data.items.add(new File(["invalid"], "bad.img"));
      return data;
    });
    await page.dispatchEvent("#screen", "dragover", { dataTransfer: transfer });
    assert(await page.locator("#dropHint").isVisible());
    await page.dispatchEvent("#screen", "drop", { dataTransfer: transfer });
    await page
      .locator("#loadHint")
      .filter({ hasText: /Wrong disk size/ })
      .waitFor({ timeout: 4000 });
    assert(await page.locator("#dropHint").isHidden());
    await transfer.dispose();
    await page.click("#files");
    await page.setInputFiles("#importDisk", {
      name: "bad.img",
      mimeType: "application/octet-stream",
      buffer: Buffer.alloc(128),
    });
    await page
      .locator("#importStatus")
      .filter({ hasText: /Wrong disk size/ })
      .waitFor({ timeout: 3000 });
    assert.deepEqual(errors, []);
    if (!process.env.WINDOWS_IMG) return;
    await page.click("#filePanel [data-dismiss]");
    const [chooser] = await Promise.all([
      page.waitForEvent("filechooser"),
      load.click(),
    ]);
    await Promise.all([
      page.waitForEvent("load", { timeout: 15000 }),
      chooser.setFiles(process.env.WINDOWS_IMG),
    ]);
    await windows();
    assert(await page.locator("#launcher").isHidden());
    await shot("desktop");
    await page.click("#pause");
    await page.waitForFunction(() => paused);
    const count = await page.evaluate(() => pc.get_instruction_counter());
    await wait(400);
    assert.equal(
      await page.evaluate(() => pc.get_instruction_counter()),
      count,
    );
    await page.click("#pause");
    await wait(380);
    await click(218, 147);
    await shot("notepad");
    await page.keyboard.type("hello world", { delay: 65 });
    await key("Alt+f");
    await wait(250);
    await key("a");
    await wait(700);
    await shot("dialog");
    await page.keyboard.type("demo.txt", { delay: 85 });
    await key("Enter");
    await wait(850);
    await shot("saved");
    await verify();
    console.log("Enhanced Mode, pause, keyboard, PS/2 and Notepad save passed");
    await page.click("#save");
    await page
      .getByText("Drive C saved in this browser", { exact: true })
      .waitFor({ timeout: 8000 });
    await page.reload();
    await windows();
    await verify();
    await page.click("#files");
    await page.selectOption("#list", "WINDOWS\\DEMO.TXT");
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.click("#get"),
    ]);
    assert.equal(fs.readFileSync(await download.path(), "utf8"), "hello world");
    await page.click("#filePanel [data-dismiss]");
    console.log("Saved disk restored and file exported");
    await restart("dos");
    await wait(5200);
    await page.getByRole("button", { name: "Start Windows" }).waitFor();
    await shot("dos");
    await verify();
    await page.keyboard.type("type windows\\demo.txt", { delay: 60 });
    await key("Enter");
    await wait(780);
    await shot("type");
    assert(
      await page.evaluate(() =>
        pc.wait_until_vga_screen_contains(/hello world/, {
          timeout_msec: 1800,
        }),
      ),
    );
    console.log("MS-DOS TYPE read the Windows document");
    await page.keyboard.type("mem", { delay: 60 });
    await key("Enter");
    await wait(720);
    await shot("mem");
    assert(
      await page.evaluate(() =>
        pc.wait_until_vga_screen_contains(/total extended memory/, {
          timeout_msec: 1800,
        }),
      ),
    );
    await restart("standard");
    await windows();
    await verify();
    await click(329, 291);
    await shot("standard");
    console.log("DOS startup and Standard Mode restart completed");
    assert.deepEqual(errors, []);
  } catch (e) {
    await shot("failure");
    throw e;
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
