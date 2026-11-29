#!/usr/bin/env bun
// codanna-sweep.ts — stop orphaned Codanna servers (their checkout is gone).
// author: Stephen Eaton
//
// `codanna serve` is one process per checkout, and it holds its index writer.
// When a worktree is removed with --force, or after a crash, the server lives
// on with a deleted cwd and holds memory for the rest of the boot. This sweep
// kills a server only when its cwd is readable and no longer exists; a live
// checkout, the caller's own included, is never touched. If the cwd cannot be
// read (lsof refused), the process is left alone — a failed probe is not proof
// of an orphan.
//
//   bun .orca/codanna-sweep.ts            # stop orphans
//   bun .orca/codanna-sweep.ts --dry-run  # report only
//
// Run it from a SessionStart hook or on a timer. Fail-soft: always exits 0.

import { existsSync, readlinkSync, realpathSync } from "node:fs";
import { sep } from "node:path";

const dryRun = process.argv.includes("--dry-run");

function out(cmd: string[]): string {
  if (!Bun.which(cmd[0])) return "";
  const p = Bun.spawnSync(cmd, { stdout: "pipe", stderr: "ignore" });
  return p.exitCode === 0 ? p.stdout.toString() : "";
}

function cwdOf(pid: number): string {
  const proc = `/proc/${pid}/cwd`;
  if (existsSync(proc)) {
    try { return readlinkSync(proc); } catch { return ""; }
  }
  // macOS: lsof prints the cwd as an "n<path>" field
  const line = out(["lsof", "-a", "-p", String(pid), "-d", "cwd", "-Fn"])
    .split("\n").find((l) => l.startsWith("n"));
  return line ? line.slice(1) : "";
}

function isAlive(pid: number): boolean {
  try { process.kill(pid, 0); return true; } catch { return false; }
}

async function terminate(pid: number): Promise<void> {
  try { process.kill(pid, "SIGTERM"); } catch { return; }
  for (let i = 0; i < 30; i++) {
    await Bun.sleep(100);
    if (!isAlive(pid)) return;
  }
  try { process.kill(pid, "SIGKILL"); } catch { /* already gone */ }
}

async function main(): Promise<void> {
  let me = process.cwd();
  try { me = realpathSync(process.cwd()); } catch { /* keep cwd */ }

  const pids = out(["pgrep", "-f", "codanna.*serve"]).split(/\s+/).filter(Boolean).map(Number);
  let stopped = 0;
  for (const pid of pids) {
    if (pid === process.pid) continue;
    const cwd = cwdOf(pid);
    if (!cwd || existsSync(cwd)) continue;            // live or unreadable: leave it
    if (cwd === me || me.startsWith(cwd + sep)) continue; // never touch the caller
    const label = `pid ${pid} cwd ${cwd}`;
    if (dryRun) {
      process.stderr.write(`codanna-sweep: would stop ${label}\n`);
      continue;
    }
    await terminate(pid);
    stopped += 1;
    process.stderr.write(`codanna-sweep: stopped ${label}\n`);
  }
  if (stopped > 0) process.stderr.write(`codanna-sweep: ${stopped} orphaned server(s) stopped\n`);
}

try { await main(); } catch { /* never block a session */ }
process.exit(0);
