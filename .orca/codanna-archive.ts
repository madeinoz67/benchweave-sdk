#!/usr/bin/env bun
// codanna-archive.ts — Orca scripts.archive: stop any Codanna server still bound to
// this worktree before Orca deletes it. The index lives inside the worktree and is
// removed with it.
// author: Stephen Eaton
//
// SIGTERM first, then SIGKILL after a short grace: a wedged watcher must not block
// the worktree deletion.

import { existsSync, readlinkSync, realpathSync } from "node:fs";
import { sep } from "node:path";

const wtRaw = process.env.ORCA_WORKTREE_PATH || process.cwd();
const wt = existsSync(wtRaw) ? realpathSync(wtRaw) : wtRaw;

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
  const pids = out(["pgrep", "-f", "codanna.*serve"]).split(/\s+/).filter(Boolean).map(Number);
  for (const pid of pids) {
    if (pid === process.pid) continue;
    const cwd = cwdOf(pid);
    if (cwd && (cwd === wt || cwd.startsWith(wt + sep))) {
      await terminate(pid);
      process.stderr.write(`codanna-archive: stopped codanna serve pid ${pid}\n`);
    }
  }
}

try { await main(); } catch { /* never block deletion */ }
process.exit(0);
