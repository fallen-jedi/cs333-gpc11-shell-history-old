# PRD: xv6 Shell Command History

**Course:** CS-333 Operating Systems, Fall 2026  
**Section / group:** CS14C / Gp-C11  
**Module:** 18. Shell command history  
**Members:**
- Syed Muhammad Ali Rizvi (470143)
- Jawad Alam (524598)
- Hassan Khan (461207)

**Base tree:** MIT xv6-riscv  
**Commit:** `fa2ddcb7ca87a77af579380a6eafd5aff163b44f`  
**Demo:** CS14C, Monday 28 December 2026, 2–5 pm  
**Deliverable names:** `CS333_Gp-C11_M18.zip`, `CS333_Gp-C11_M18.pdf`

---

## 1. Problem

Stock xv6 `sh` forgets every line after it runs. There is no way to inspect what the current shell has already executed. This module adds a bounded, numbered command history inside the shell process.

The OS idea is process-local state: history lives in the `sh` address space, so it exists only while that shell lives, and a child or a second shell cannot see it.

---

## 2. Goals

1. Record non-blank commands entered in the current `sh` process.
2. Provide a numbered `history` built-in.
3. Bound storage and define full-buffer behaviour.
4. Keep all other xv6 shell and kernel behaviour unchanged.
5. Produce three reproducible tests: empty history, command order, and full buffer.
6. Support the report analysis: shell process lifetime and bounded-storage trade-offs.

## 3. Non-goals

These are out of scope unless a later requirement appears:

- Kernel syscalls or a `/history` file
- Persistent history across `sh` restarts
- `!n` / `!!` replay, arrow-key editing, or tab completion
- Sharing history between shells
- Changing `cd`, pipes, redirection, or the parser

---

## 4. Current shell (baseline)

Relevant facts from `user/sh.c` at the recorded commit:

- `sh` is a user program started by `init`. If `sh` exits, `init` starts a new one.
- Each loop: print `$ `, `gets` into `buf[100]`, skip leading space/tab, ignore blank lines.
- `cd` is a parent built-in. Other commands are `fork` + `runcmd` + `wait`.
- `gets` keeps the trailing newline and stops at 99 characters.
- xv6 `printf` supports `%d` and `%s`, not width specifiers.
- There is no `history` program on `fs.img`, so `history` must be a built-in.

---

## 5. Functional requirements

| ID | Requirement |
|---|---|
| R1 | After a non-blank line is accepted, store that command in this shell's history. |
| R2 | Blank lines and leading whitespace-only lines are not stored. |
| R3 | `history` is a parent built-in, like `cd`. It does not `fork`/`exec`. |
| R4 | `history` prints one line per stored command: `N command`, with `N` starting at 1 for the oldest command still stored. |
| R5 | Empty history prints nothing except the next `$ ` prompt. The `history` built-in is not stored, so this case is observable. |
| R6 | Storage is a ring of `HIST_MAX = 16` entries. Each entry holds one command of at most 99 characters, newline stripped. |
| R7 | When the buffer is full, the oldest entry is dropped and the new command is stored. Remaining commands stay in chronological order. |
| R8 | The `history` built-in is not stored. Failed commands and `cd` are stored. |
| R9 | `cd` and failed commands are stored. |
| R10 | Extra arguments (`history foo`) print `history: too many arguments` and do not change the stored list. |
| R11 | A token that is not exactly `history` (`historyx`) is executed as a normal command. |
| R12 | No kernel, Makefile `UPROGS`, or other user program is changed for the core feature. |
| R13 | Existing commands (`ls`, `echo`, `cat`, `cd`, pipes, redirection) behave as before. |

### Display contract

```
$ history
$ echo hello
hello
$ ls
...
$ history
1 echo hello
2 ls
```

Numbers are positions in the current buffer, not lifetime counters. After wrap-around, the new oldest command is again `1`.

---

## 6. Design

### 6.1 Where history lives

Static arrays in `user/sh.c`:

- `hist[HIST_MAX][HIST_LEN]`
- `hist_n` — current occupancy, `0..HIST_MAX`
- `hist_head` — index of the oldest entry

No `malloc`. The bound is a compile-time constant, so the shell cannot grow without limit.

### 6.2 Lifetime

History is ordinary process memory:

- `fork` copies it into the child, but the child immediately `exec`s or `exit`s, so the copy is discarded.
- A second `sh` (user types `sh`) starts with empty history.
- If `sh` exits, `init` starts a fresh `sh` with empty history.

That is the analysis point for "shell process lifetime".

### 6.3 Full buffer

Ring overwrite of the oldest slot. Trade-off to document:

- Bounded memory, predictable size: `16 * 100` bytes of command text.
- Old commands disappear; there is no disk spill.
- 16 is large enough to demo wrap-around and small enough that a runaway script cannot retain unbounded input.

### 6.4 Control flow in `main`

1. Read line.
2. Skip leading whitespace; ignore blank lines.
3. Strip the newline into a working copy.
4. If the line is the `history` built-in, print or reject extra args in the parent. Do not store it.
5. Else append the command to the ring, then run `cd` in the parent or the existing `fork` / `parsecmd` / `wait` path.

Recording happens before execution so failed commands still appear.

---

## 7. Files

| File | Change |
|---|---|
| `xv6-riscv/user/sh.c` | History storage, built-in, record-on-accept |
| `xv6-riscv/tests/history_tests.py` | QEMU driver for the three required cases |
| `PRD.md` | This document |
| `README.md` | Group, module, commit, build/run, test instructions |

Kernel sources stay untouched.

---

## 8. Test plan

At least three reproducible cases. Record expected vs actual output.

| Case | Input | Expected |
|---|---|---|
| T1 empty | Fresh shell, `history` | No numbered lines; next prompt appears |
| T2 order | `echo one`, `echo two`, `history` | `1 echo one`, `2 echo two` |
| T3 full | 17 distinct `echo` commands, then `history` | Oldest `echo` gone; 16 entries remain; order preserved |
| T4 invalid | `history extra` | `history: too many arguments` |
| T5 lifetime | `echo persist`, Ctrl-D, wait for `init: starting sh`, `history` | Empty again |

T4 is the invalid-input case. T1–T3 are the module minimum (empty, order, full).

Host runner: `python3 xv6-riscv/tests/history_tests.py` boots `make qemu`, types commands on the console, and checks the transcript.

Manual demo path is the same commands typed in `make qemu`.

---

## 9. Analysis plan (for the report)

The report must explain, with the test table or a short trace:

1. Why history is user-space shell state, not a kernel table.
2. What happens to history when `sh` exits and `init` starts a new shell.
3. Why a bounded ring is used instead of an unbounded list (`malloc` / file).
4. What is lost on wrap-around.
5. Why `history` must be a built-in and must run in the parent.

Limitations to state: no persistence, no replay, no sharing, line length capped by `gets`.

---

## 10. Submission checklist

- [ ] Core history + numbered built-in
- [ ] Bound and full-buffer behaviour documented
- [ ] Three+ tests with expected vs actual
- [ ] Invalid-input handling documented
- [ ] README: section, group, module, names, CMS IDs, commit, build/run
- [ ] `make clean` before zip
- [ ] PDF report 3–5 pages + contribution table
- [ ] AI-use / attribution declaration
- [ ] Live demo ready for 28 December

---

## 11. Work order

1. Freeze this PRD and the design decisions in §5–§6.
2. Implement history in `user/sh.c` only.
3. Boot xv6 and type T1–T4 by hand if needed.
4. Add the QEMU test script and record output.
5. Write README.
6. Report and contribution table after the code is stable.

Ethics note: xv6, the handout, and any assisted code must be cited. Each member must be able to explain the ring buffer, why `history` is a built-in, and the test results.
