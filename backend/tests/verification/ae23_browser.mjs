import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createHash, X509Certificate } from "node:crypto";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { join } from "node:path";
import { setTimeout as delay } from "node:timers/promises";

const runtime = process.argv[2];
const origin = "https://127.0.0.1:18443";
const fixture = JSON.parse(
  await readFile(
    new URL("../fixtures/synthetic_life_pricing.json", import.meta.url),
  ),
);
const profile = await mkdtemp(join(runtime, "chrome-"));
const certificate = new X509Certificate(
  await readFile(join(runtime, "local.crt")),
);
const pin = createHash("sha256")
  .update(certificate.publicKey.export({ type: "spki", format: "der" }))
  .digest("base64");
const browser = spawn(
  process.env.AE23_CHROME ??
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  [
    "--headless",
    "--no-first-run",
    "--disable-background-networking",
    "--no-proxy-server",
    "--disable-gpu",
    `--ignore-certificate-errors-spki-list=${pin}`,
    `--user-data-dir=${profile}`,
    "--remote-debugging-port=0",
    "about:blank",
  ],
  { stdio: "ignore" },
);
let socket;
let sequence = 0;

async function until(check, message) {
  for (const deadline = Date.now() + 20000; Date.now() < deadline;) {
    try {
      const result = await check();
      if (result) return result;
    } catch {}
    await delay(100);
  }
  throw new Error(message);
}

function rpc(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++sequence;
    const onMessage = ({ data }) => {
      const response = JSON.parse(data);
      if (response.id !== id) return;
      clearTimeout(timer);
      socket.removeEventListener("message", onMessage);
      if (response.error) reject(new Error(`CDP ${method} failed`));
      else resolve(response.result);
    };
    const timer = setTimeout(() => {
      socket.removeEventListener("message", onMessage);
      reject(new Error(`CDP ${method} timed out`));
    }, 10000);
    socket.addEventListener("message", onMessage);
    socket.send(JSON.stringify({ id, method, params }));
  });
}

async function evaluate(expression) {
  const response = await rpc("Runtime.evaluate", {
    expression,
    returnByValue: true,
    awaitPromise: true,
  });
  assert.equal(
    response.exceptionDetails,
    undefined,
    "Browser evaluation failed",
  );
  return response.result.value;
}

async function key(key, windowsVirtualKeyCode, code = key) {
  const data = { key, code, windowsVirtualKeyCode };
  if (key === "Enter") data.text = "\r";
  if (/^[a-z0-9 .]$/i.test(key)) data.text = key;
  try {
    await rpc("Input.dispatchKeyEvent", { ...data, type: "keyDown" });
    await rpc("Input.dispatchKeyEvent", { ...data, type: "keyUp" });
  } catch (error) {
    throw new Error(`Keyboard ${code}: ${error.message}`);
  }
}

async function focus(expression) {
  for (let index = 0; index < 80; index++) {
    if (await evaluate(expression)) return;
    await key("Tab", 9);
  }
  throw new Error(`Keyboard could not focus ${expression}`);
}

async function activate(label) {
  await focus(
    `document.activeElement.textContent.trim() === ${JSON.stringify(label)}`,
  );
  await key("Enter", 13);
}

async function fill(id, value) {
  await focus(`document.activeElement.id === ${JSON.stringify(id)}`);
  const expected = String(value);
  if (await evaluate("document.activeElement.value") === expected) return;
  const index = await evaluate(`document.activeElement.tagName === "SELECT" ?
    [...document.activeElement.options].findIndex(option => option.value === ${JSON.stringify(String(value))}) : null`);
  if (index === null) {
    const length = await evaluate("document.activeElement.value.length");
    await key("End", 35);
    for (let i = 0; i < length; i++) await key("Backspace", 8);
    await rpc("Input.insertText", { text: String(value) });
  } else {
    assert.ok(index > 0, `Expected reviewed option for ${id}`);
    for (const character of expected) {
      const upper = character.toUpperCase();
      const code = /[0-9]/.test(character) ? "Digit" + character : "Key" + upper;
      await key(character, upper.charCodeAt(0), code);
      if (await evaluate("document.activeElement.value") === expected) break;
    }
  }
  assert.equal(
    await evaluate("document.activeElement.value"),
    expected,
    `${id} (native option index ${index})`,
  );
}

async function announce(fragment) {
  try {
    await until(
      () =>
        evaluate(`document.activeElement.getAttribute("role") === "status" &&
    document.activeElement.textContent.includes(${JSON.stringify(fragment)})`),
      `Expected focused status: ${fragment}`,
    );
  } catch (error) {
    const state = await evaluate(`({ active: document.activeElement.tagName,
      statuses: [...document.querySelectorAll("[role=status]")].map(node => node.textContent) })`);
    throw new Error(`${error.message}; observed ${JSON.stringify(state)}`);
  }
}

async function see(fragment) {
  await until(
    () =>
      evaluate(`document.body.innerText.includes(${JSON.stringify(fragment)})`),
    `Expected visible text: ${fragment}`,
  );
}

try {
  const port = await until(
    async () =>
      (await readFile(join(profile, "DevToolsActivePort"), "utf8")).split(
        "\n",
      )[0],
    "Chrome DevTools did not start",
  );
  const [target] = await (
    await fetch(`http://127.0.0.1:${port}/json/list`)
  ).json();
  socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.addEventListener("open", resolve, { once: true });
    socket.addEventListener("error", reject, { once: true });
  });

  const tokens = JSON.parse(
    await readFile(join(runtime, "browser-sessions.json"), "utf8"),
  );
  async function openWithSession(token) {
    const cookie = await rpc("Network.setCookie", {
      name: "__Host-advisorone-session",
      value: token,
      url: origin,
      path: "/",
      secure: true,
      httpOnly: true,
    });
    assert.equal(
      cookie.success,
      true,
      "Install the real synthetic OIDC session",
    );
    const navigation = await rpc("Page.navigate", {
      url: origin + "/workspaces",
    });
    assert.equal(navigation.errorText, undefined);
    await see("Start a workspace");
  }
  await openWithSession(tokens[0]);
  console.log("Browser opened the real authenticated workspace page");
  await activate("Start a workspace");
  await see("Workspace draft");
  const workspace = await evaluate(
    'new URL(location.href).searchParams.get("id")',
  );
  assert.match(workspace, /^[a-f0-9-]{36}$/);
  await focus('document.activeElement.name === "customer-mode"');
  await key("ArrowRight", 39);
  await fill("confirmed-age", 35);
  await activate("Confirm and save facts");
  await announce("Confirmed facts saved");
  console.log("Browser confirmed prospect facts by keyboard");
  // Confirmation refreshes the page and remounts the quote forms for the new version.
  await until(
    () => evaluate('document.querySelector("input[name=version]").value === "2"'),
    "Expected the confirmed workspace revision after refresh",
  );

  await activate("Start Life quote");
  await announce("Answer the questions");
  const lifeAge = await evaluate(
    'document.querySelector("label[for=life-age]").textContent',
  );
  const releaseQuestions = JSON.parse(
    await readFile(join(runtime, fixture.release_id, "questions.json"), "utf8"),
  );
  assert.equal(lifeAge, releaseQuestions.age);
  for (let step = 0; step < 4; step++) {
    const names = await evaluate(
      '[...document.querySelectorAll("input[id^=life-],select[id^=life-]")].map(input => input.name)',
    );
    for (const name of names)
      await fill("life-" + name, fixture.defaults[name]);
    await activate("Continue quote");
    await until(
      () =>
        evaluate('document.activeElement.getAttribute("role") === "status"'),
      "Expected evaluation status",
    );
    if (
      (await evaluate("document.activeElement.textContent")).includes(
        "Indicative Life quote available",
      )
    )
      break;
    await announce("Answer the questions");
  }
  await announce("Indicative Life quote available");
  await see("ZAR 390.29");
  await activate("Open current Life session");
  await see("Select as preferred quote");
  await activate("Select as preferred quote");
  await announce("Preferred quote saved");
  await activate("Edit inputs for this quote");
  await announce("Review the saved answers");
  await fill("life-cover_amount", 2000000);
  await activate("Continue quote");
  await announce("Indicative Life quote available");
  await see("ZAR 1000000.00");
  await see("ZAR 2000000.00");

  const contribution = await evaluate(
    'document.querySelector("[name=monthly_contribution]").id',
  );
  const term = await evaluate(
    'document.querySelector("[name=term_years][type=number]:not([id^=life-])").id',
  );
  await fill(contribution, "1000.00");
  await fill(term, 5);
  await activate("Evaluate Endowment quote");
  await announce("Indicative Endowment quote available");
  await see("ZAR 60000.00");

  assert.equal(
    await evaluate(
      'fetch("/api/v1/auth/logout", {method:"POST"}).then(response=>response.status)',
    ),
    204,
  );
  await openWithSession(tokens[1]);
  await activate("Reopen draft " + workspace);
  await see("Workspace draft");
  assert.equal(
    await evaluate('new URL(location.href).searchParams.get("id")'),
    workspace,
  );
  await activate("Find saved Life sessions");
  await see("Open Life session 1");
  await activate("Open Life session 1");
  await see("ZAR 1000000.00");
  await see("ZAR 2000000.00");
  console.log(
    "AE23 browser keyboard: authenticated start, focus, accessible labels and status, Life quote/revision/preference, Endowment, and authorised resume passed",
  );
} finally {
  socket?.close();
  browser.kill();
  await new Promise((resolve) => {
    if (browser.exitCode !== null) resolve();
    else browser.once("exit", resolve);
  });
  await rm(profile, { recursive: true, force: true });
}
