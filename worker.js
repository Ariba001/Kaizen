// Runs the player's Python away from the page, so an endless loop can be stopped.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

const load = async (name, how) => {
  const reply = await fetch(name);
  if (!reply.ok) throw new Error(`Could not load ${name}`);
  return reply[how]();
};
const ready = (async () => {
  const python = await loadPyodide();
  python.unpackArchive(await load("kaizen.zip", "arrayBuffer"), "zip", { extractDir: "/kaizen" });
  python.runPython(await load("in_browser.py", "text"));
  return python;
})();
const NEEDS = { arrays: ["numpy"], tables: ["numpy", "pandas"], charts: ["matplotlib"] };

onmessage = async ({ data: { job, code, data } }) => {
  try {
    const python = await ready;
    await python.loadPackage(NEEDS[data] ?? []);
    await python.loadPackagesFromImports(code);
    postMessage({ started: true }); // the time limit counts from here
    postMessage({ result: JSON.parse(python.globals.get("answer")(JSON.stringify(job))) });
  } catch (problem) {
    postMessage({ result: { problem: `Python didn't start here. ${problem.message}` } });
  }
};
