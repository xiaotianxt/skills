---
name: ghc-offload
description: Offload heavy builds, test suites, benchmarks, or parallel batch jobs from this Mac to CMU GHC Linux cluster machines (ghcNN.ghc.andrew.cmu.edu) over SSH, with a bounded host pool and reused connections. Use when a task is CPU-heavy, will run more than ~10 minutes locally, or splits into many independent shards that would benefit from several Linux machines. Do not use for quick commands, macOS-only builds, GPU work, or jobs that need local secrets.
---

# GHC Offload

The GHC cluster machines are shared CMU student computer-lab machines. Students
may use them for coursework and builds, but other people use the same machines,
sometimes sitting at them. The user is entitled to use them fully; the limits
below protect the account and the campus network: few hosts, few connections,
clean up afterwards.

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
  ask the user. Repeated failed logins can lock the Andrew account. Log in
  only with the GHC key below; never use `~/bin/sshpass-ssh`, `ghc-proxy`, the
  `ghc` fish function, or any password.
- **No persistence.** No cron jobs, systemd user units, daemons, or `nohup`
  jobs that outlive the task, unless the user asks.

## Workflow

### 1. Authentication (already set up)

`~/.ssh/config` maps `ghcNN` to `ghcNN.ghc.andrew.cmu.edu` and logs in with a
dedicated key, `~/.ssh/id_ghc_ed25519`, with no password or agent prompt.
`ControlMaster auto` with `ControlPersist 4h` turns the first connection to a
host into a master that later `ssh`/`rsync` calls reuse.

Why a key: GHC hosts have no `/etc/krb5.keytab`, so Kerberos (GSSAPI) login
cannot work there even with a valid ticket. The public key is published in
AFS at `~/sshpub/authorized_keys` (ACL `system:anyuser rl`, public keys only)
and linked from `~/.ssh/authorized_keys2`, because sshd reads it before the
login has AFS tokens. Never widen the ACL on `~/.ssh` itself: it holds
private keys.

Consequence: a key login has **no AFS tokens**. The AFS home is unreadable
(`.bashrc: Permission denied` and an `aklog` warning at login are expected),
and nothing can be written there. Work only in `/tmp/$USER`.

If key login fails with `Permission denied`, stop and tell the user; do not
fall back to passwords.

### 2. Pick a small pool by name

Choose hosts without probing the cluster: hosts the user named, else
`best-ghc --cached-only` (reads a cache file, no network) and the next few
numbers after it. Connect to each once:

```bash
ssh -o BatchMode=yes -o ConnectTimeout=10 ghc41 true
```

Individual hosts are often down: no SSH answer, or
`kex_exchange_identification: Connection closed by remote host`. That host is
unusable, not the network. Replace it with one other named host at most once
per pool slot; if fewer hosts come up than planned, run with fewer. A first
visit to a host records its host key (`StrictHostKeyChecking accept-new`); a
*changed* host key is refused, so report it rather than editing
`known_hosts`.

Then check each host once over its master:

```bash
ssh ghc41 'nproc; cat /proc/loadavg; who; df -h /tmp | tail -1'
```

Prefer idle hosts: skip one whose 1-minute load average is already above
`nproc / 2`, or that has someone at the console (`who` shows a `:0` or `tty`
session). A shared host runs your shard slower and makes it the straggler.

The first time in a session, also check the platform and tools
(`. /etc/os-release; echo $PRETTY_NAME`, compiler versions; ghc41 was Ubuntu
24.04 with 8 cores). There is no sudo. If a toolchain is missing, install it
under `/tmp/$USER` (for example `RUSTUP_HOME`/`CARGO_HOME` there) only if the
user agrees; it is per-host and may be wiped.

### 3. Ship the code

Key logins cannot use the AFS home, so copy the code to each host's local
disk:

```bash
ssh ghc41 'mkdir -p -m 700 /tmp/$USER/<project>'   # rsync won't create parents
rsync -az --delete \
  --exclude .git --exclude target --exclude node_modules --exclude .env \
  ./ ghc41:/tmp/$USER/<project>/
```

Exclude secrets (`.env`, keys, tokens, credential files) and build outputs.
`/tmp` is per-host, so copy to each pool host, and assume it may be wiped.

### 4. Run in the background

Run each host's share as a background Bash job with a log file, so the agent
is not blocked and the output survives. Use every core:

```bash
ssh ghc41 'cd /tmp/$USER/<project> && make -j$(nproc)' \
  > "$TMPDIR/ghc41.log" 2>&1
```

For sharded work, give each host a fixed shard (`--shard 1/4`,
`--partition`, a slice of the parameter list) rather than having hosts pull
work dynamically. Keep one job per host unless the jobs are small and the
host is idle.

If another user starts heavy work or sits down at a host mid-run, move that
shard elsewhere in the pool; do not grow the pool to compensate.

### 5. Collect and clean up

```bash
rsync -az ghc41:/tmp/$USER/<project>/<artifacts> ./<local-dir>/
ssh ghc41 'pkill -u $USER -f "<project>"; rm -rf /tmp/$USER/<project>'
ssh -O exit ghc41
```

Kill only your own processes for this task, delete the `/tmp` copy unless the
user wants to reuse it soon, and close each master. Report which hosts ran
which shards and where the logs and artifacts are.

## Local helpers

- `~/bin/best-ghc --cached-only`: print the last cached good host, no network.
- `~/bin/ghcfs`: mount the AFS home over sshfs (interactive user tool).
- `~/bin/ghc-proxy`, `~/bin/sshpass-ssh`, fish `ghc`: password-based login
  helpers for the user. Agents must not use them.
- `~/sshpub` in AFS: revoke agent access by deleting
  `~/sshpub/authorized_keys` (needs a password login with AFS tokens).
