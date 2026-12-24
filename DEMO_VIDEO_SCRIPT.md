# Demo video script — Gp-C11 Module 18

**Title:** xv6 shell command history  
**Length:** about 6–8 minutes  
**Setup:** terminal in `xv6-riscv`, QEMU already built (`make qemu`)  
**On camera:** one speaker is enough; the other two can handle QEMU and the README.

Speak in short sentences. Pause after each `history` so the numbers are readable.

---

## 0. Open (20s)

**Screen:** README with names, CMS IDs, group Gp-C11, module 18.

**Say:**  
This is CS-333 group C11. We implemented module 18, shell command history, on xv6 RISC-V. History lives inside the shell process. It is bounded to 16 commands. The kernel is unchanged.

---

## 1. Boot (20s)

**Type:**
```
cd xv6-riscv
make qemu
```

**Say:**  
We boot with make qemu. init starts the shell. The prompt is ready.

Wait for `$`.

---

## 2. Empty history (25s)

**Type:**
```
history
```

**Say:**  
On a fresh shell, history prints nothing. We do not store the history command itself, so the empty case is visible.

---

## 3. Order (40s)

**Type:**
```
echo one
echo two
history
```

**Say:**  
The commands are stored in the order we typed them. history numbers them from 1. echo one is first, echo two is second.

---

## 4. Built-ins and failures (50s)

**Type:**
```
cd .
nosuchcmd
history
```

**Say:**  
cd is a parent built-in, and it is still stored. A missing program fails, but the failed line is stored too. History records what we typed, not only successful commands.

---

## 5. Invalid input (30s)

**Type:**
```
history extra
```

**Say:**  
history does not take arguments. The shell prints an error and does not treat this as a normal program.

---

## 6. Full buffer (70s)

**Say:**  
The ring holds 16 commands. We will type more than that and show the oldest entry disappearing.

**Type:** `echo n1` through `echo n17`, then:
```
history
```

**Say:**  
There are 16 lines. echo n1 is gone. The list now starts at echo n2 and ends at echo n17. That is the full-buffer rule: drop the oldest, keep the rest in order.

If typing 17 lines is too slow on camera, run them quickly and linger on the final `history` output.

---

## 7. Nested shell and lifetime (70s)

**Type:**
```
echo outer
sh
history
```

**Say:**  
This inner shell is a new process. Its history is empty, even though the outer shell already ran echo outer.

**Type:** Ctrl-D, then:
```
history
```

**Say:**  
The inner shell exited. The outer shell still has its own history, including the sh command. Address spaces are not shared.

**Type:** Ctrl-D again. Wait for `init: starting sh`, then:
```
history
```

**Say:**  
init started a new shell. The old history is gone, because it lived in the old process memory.

---

## 8. Original shell still works (30s)

**Type:**
```
ls
echo hi | cat
```

**Say:**  
ls and pipes still work. We only added history. We did not change the parser or the kernel.

---

## 9. Tests and close (40s)

Leave QEMU with Ctrl-A X.

**Type:**
```
python3 tests/history_tests.py
```

**Say:**  
The same cases are automated. Empty, order, wrap, invalid input, nested shell, and restart all pass. The source change is only user/sh.c. Thank you.

**End screen:** group names and `CS333_Gp-C11_M18`.

---

## Shot list

1. README / title card  
2. `make qemu` boot  
3. Empty `history`  
4. Ordered `history`  
5. `cd`, failed command, `history extra`  
6. Wrap-around `history`  
7. Nested `sh`, then Ctrl-D restart  
8. `ls` and a pipe  
9. Automated test run  

## Recording notes

- Use a large terminal font.
- Do not scroll away before the numbered lines are visible.
- If QEMU sticks, stop it and start `make qemu` again; history will be empty, which is expected.
- Keep the spoken analysis on three points: process lifetime, parent built-in, bounded ring.
