---
name: ghc-offload
description: Offload heavy builds, test suites, benchmarks, or parallel batch jobs from this Mac to CMU GHC Linux cluster machines (ghcNN.ghc.andrew.cmu.edu) over SSH, with a bounded host pool and reused connections. Use when a task is CPU-heavy, will run more than ~10 minutes locally, or splits into many independent shards that would benefit from several Linux machines. Do not use for quick commands, macOS-only builds, GPU work, or jobs that need local secrets.
---

# GHC Offload

The GHC cluster machines are shared CMU student computer-lab machines. Students
may use them for coursework and builds, but other people use the same machines,
sometimes sitting at them. Treat them as a polite guest: few hosts, few
connections, bounded load, clean up afterwards.

## When offloading is worth it

Offload when at least one holds:

- the job would occupy this Mac for more than ~10 minutes (full builds, large
  test suites, fuzzing, sweeps, benchmarks that need clean Linux numbers);
- the work splits into independent shards (test partitions, parameter sweeps,
  per-crate or per-package builds) that can run on several hosts at once;
- the job needs Linux specifically.

Stay local when the job is short, needs macOS, needs a GPU, or needs secrets,
credentials, or data the user has not cleared for a shared university machine.
Copying the code over plus warming caches costs minutes; small jobs lose.

## Hard limits

These are not tuning knobs; raise one only when the user says so in chat.

- **No scanning.** Never loop over `ghc10`..`ghc99` (or any range) to find live
  hosts, never run `best-ghc --refresh`, and never set `GHC_ALLOW_SCAN=1` or
  `GHCFS_ALLOW_SCAN=1`. Port-sweeping a university subnet looks like an attack
  to campus security and can get the account blocked.
- **Pool size: at most 4 hosts per task** by default (user may approve up to 8).
- **Connection budget: at most 2 connection attempts per pool slot.** One SSH
  master connection per host, kept open and reused; all commands, `rsync`, and
  `scp` ride on that master.
- **Auth failures stop the task.** After one authentication failure, stop and
  ask the user. Repeated failed logins can lock the Andrew account. Never use
  `~/bin/sshpass-ssh`, `ghc-proxy`, or any plaintext password; never type a
  password.
- **CPU share: at most half of `nproc` per host**, run under `nice -n 10`.
  Skip a host whose 1-minute load average is already above `nproc / 2`, or that
  has someone logged in at the console (`who` shows a `:0` or `tty` session).
- **No persistence.** No cron jobs, systemd user units, daemons, or `nohup`
  jobs that outlive the task, unless the user asks.

## Workflow

### 1. Authenticate once

Local `~/.ssh/config` already maps `ghcNN` to `ghcNN.ghc.andrew.cmu.edu`, uses
Kerberos (GSSAPI) first, and enables `ControlMaster auto` with
`ControlPersist 4h`, so the first successful `ssh` becomes a reusable master.

```bash
klist   # is there an ANDREW.CMU.EDU ticket?
```

A launchd agent (`edu.cmu.andrew.krb-keepalive`, script `~/bin/krb-keepalive`,
log `~/Library/Logs/krb-keepalive.log`) renews the ticket every 4 hours and
re-obtains it from the Keychain password when renewal is no longer possible.
If `klist` shows no ticket, run `launchctl kickstart gui/$(id -u)/edu.cmu.andrew.krb-keepalive`
once and read the log. If the log says the password was rejected, stop and ask
the user to run `kinit --keychain --renewable yupeit@ANDREW.CMU.EDU` themselves.
Never handle the password.

GHC hosts drop SSH from off-campus addresses before the handshake
(`kex_exchange_identification: Connection closed by remote host`). That is a
network problem, not an auth problem: a valid ticket does not help. Off campus,
the user must connect the CMU VPN (or provide a working jump host) first; ask
rather than trying other routes.

### 2. Pick a small pool by name

Choose hosts without probing the cluster:

1. hosts the user named, else
2. `best-ghc --cached-only` (reads a cache file, no network) plus the next few
   numbers after it, for example `ghc27 ghc28 ghc29 ghc30`.

Open a master per host and check it, one host at a time:

```bash
for h in ghc27 ghc28 ghc29 ghc30; do
  ssh -o BatchMode=yes -o ConnectTimeout=10 -fN "$h" && ssh -O check "$h"
done
```

`BatchMode=yes` makes a missing ticket fail fast instead of prompting. If a
host fails for a non-auth reason (timeout, refused), replace it with one other
named host at most once. If fewer hosts come up than planned, run with fewer.

Then check each host once over its master:

```bash
ssh ghc27 'nproc; cat /proc/loadavg; who; df -h /tmp | tail -1'
```

The first time in a session, also check the platform and tools
(`. /etc/os-release; echo $PRETTY_NAME`, compiler versions). There is no sudo;
install user toolchains (rustup, uv, nvm) under the home directory only if the
user agrees, and watch the AFS quota (`fs lq ~`).

### 3. Ship the code

The home directory is AFS and shared by every GHC host, but AFS is slow for
builds and has a small quota. Build on each host's local disk:

```bash
rsync -az --delete \
  --exclude .git --exclude target --exclude node_modules --exclude .env \
  ./ ghc27:/tmp/$USER/<project>/
```

Exclude secrets (`.env`, keys, tokens, credential files) and build outputs.
`/tmp` is per-host, so copy to each pool host, and assume it may be wiped.

### 4. Run with bounded parallelism

Run each host's share as a background Bash job with a log file, so the agent
is not blocked and the output survives:

```bash
ssh ghc27 'cd /tmp/$USER/<project> && nice -n 10 make -j$(( $(nproc) / 2 ))' \
  > "$TMPDIR/ghc27.log" 2>&1
```

For sharded work, give each host a fixed shard (`--shard 1/4`,
`--partition`, a slice of the parameter list) rather than having hosts pull
work dynamically. Keep one job per host unless the jobs are small and the
host is idle.

If a host's load jumps or a console user appears mid-run, stop that shard and
rerun it elsewhere in the pool; do not grow the pool to compensate.

### 5. Collect and clean up

```bash
rsync -az ghc27:/tmp/$USER/<project>/<artifacts> ./<local-dir>/
ssh ghc27 'pkill -u $USER -f "<project>"; rm -rf /tmp/$USER/<project>'
ssh -O exit ghc27
```

Kill only your own processes for this task, delete the `/tmp` copy unless the
user wants to reuse it soon, and close each master. Report which hosts ran
which shards and where the logs and artifacts are.

## Local helpers

- `~/bin/best-ghc --cached-only`: print the last cached good host, no network.
- `~/bin/ghcfs`: mount the AFS home over sshfs (interactive user tool).
- `~/bin/ghc-proxy`, `~/bin/sshpass-ssh`: password-based jump helpers for
  `linux-*` hosts. Agents must not use them.
