import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { resolve } from "node:path";

const repo = resolve(import.meta.dirname, "..");

export function packageCanon(sceneId, packagePath, extraSceneIds = []) {
  const python =
    process.env.BENCH_PYTHON ||
    (existsSync(resolve(repo, ".venv/bin/python")) ? resolve(repo, ".venv/bin/python") : "python3");
  const pythonPath = [repo, resolve(repo, "packages/worldkeeper/src"), process.env.PYTHONPATH]
    .filter(Boolean)
    .join(":");
  try {
    const output = execFileSync(
      python,
      [
        "-m",
        "bench.package_canon",
        "--package",
        resolve(packagePath),
        "--scene",
        sceneId,
        ...extraSceneIds.flatMap((id) => ["--extra", id]),
      ],
      {
        cwd: repo,
        env: { ...process.env, PYTHONPATH: pythonPath },
        encoding: "utf8",
        stdio: ["ignore", "pipe", "pipe"],
      },
    );
    return JSON.parse(output);
  } catch (error) {
    const stderr = error?.stderr?.toString() || error?.message || String(error);
    throw new Error(`Python package canon failed: ${stderr}`);
  }
}
