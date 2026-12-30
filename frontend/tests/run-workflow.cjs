const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const buildDir = fs.mkdtempSync(path.join(os.tmpdir(), "nurturecare-tests-"));
const tsc = path.resolve("node_modules/typescript/bin/tsc");
const compile = spawnSync(
  process.execPath,
  [
    tsc,
    "src/mocks/demo.ts",
    "src/services/workflow.ts",
    "src/app/router/routes.ts",
    "src/features/auth/permissions.ts",
    "src/features/clinic/contracts.ts",
    "--module",
    "commonjs",
    "--target",
    "es2022",
    "--outDir",
    buildDir,
    "--skipLibCheck",
  ],
  { cwd: process.cwd(), encoding: "utf8" },
);

if (compile.status !== 0) {
  process.stdout.write(compile.stdout);
  process.stderr.write(compile.stderr);
  fs.rmSync(buildDir, { recursive: true, force: true });
  process.exit(compile.status || 1);
}

const test = spawnSync(
  process.execPath,
  ["--test", "tests/workflow.cjs", "tests/auth-permissions.cjs", "tests/api-session.cjs", "tests/clinic-workflow.cjs"],
  {
    cwd: process.cwd(),
    encoding: "utf8",
    env: { ...process.env, NC_TEST_BUILD: buildDir },
  },
);

process.stdout.write(test.stdout);
process.stderr.write(test.stderr);
fs.rmSync(buildDir, { recursive: true, force: true });
process.exit(test.status || 0);
