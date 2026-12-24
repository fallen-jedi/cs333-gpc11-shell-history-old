# CS333 Gp-C11 — Module 18: Shell command history

**Section:** CS14C  
**Group:** Gp-C11  
**Module:** 18. Shell command history  

| Name | CMS ID |
|---|---|
| Syed Muhammad Ali Rizvi | 470143 |
| Jawad Alam | 524598 |
| Hassan Khan | 461207 |

## Base system

- Tree: [mit-pdos/xv6-riscv](https://github.com/mit-pdos/xv6-riscv)
- Commit: `fa2ddcb7ca87a77af579380a6eafd5aff163b44f`
- Build environment: Fedora Linux, `riscv64-linux-gnu-gcc`, QEMU 10.2.2
- Requirements and design: `PRD.md`
- Source: https://github.com/fallen-jedi/cs333-gpc11-shell-history

## Build and run

```
cd xv6-riscv
make qemu
```

Leave QEMU with `Ctrl-A X`.

## History behaviour

`sh` stores the last 16 non-blank commands in a ring in the shell process. The `history` built-in is not stored. It prints:

```
1 echo hello
2 ls
```

When the ring is full, the oldest command is dropped. Extra arguments print `history: too many arguments`. History is lost when that `sh` process exits.

## Tests

```
python3 xv6-riscv/tests/history_tests.py
cd xv6-riscv && python3 test-xv6.py -q usertests
```

Latest history run: all cases in `xv6-riscv/tests/history_tests.out` passed. `usertests -q` printed `ALL TESTS PASSED`.

Demo narration: `DEMO_VIDEO_SCRIPT.md`. Report: `CS333_Gp-C11_M18.pdf`.

Manual check in `make qemu`:

1. Fresh shell: `history` prints nothing
2. `echo one`, `echo two`, `history` — commands appear in order
3. More than 16 commands, then `history` — only 16 lines, oldest gone
4. `history extra` — error message
5. Ctrl-D to end `sh`; the restarted shell has empty history

## Changed files

- `xv6-riscv/user/sh.c` — bounded numbered history
- `xv6-riscv/tests/history_tests.py` — QEMU tests

## Attribution

xv6 is from MIT PDOS. Course requirements are from the CS-333 Fall 2026 handout. AI assistance was used for drafting and implementation; the group is responsible for verifying the code and explaining it in the viva.
