import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

process.env.GITHUB_PAGES = "true";

const nextBin = fileURLToPath(new URL("../node_modules/next/dist/bin/next", import.meta.url));
const result = spawnSync(process.execPath, [nextBin, "build"], {
  env: process.env,
  stdio: "inherit"
});

process.exit(result.status ?? 1);
