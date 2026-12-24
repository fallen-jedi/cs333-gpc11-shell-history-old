#!/usr/bin/env python3
"""Drive xv6 under QEMU and check shell history plus basic shell regressions."""

import os
import re
import subprocess
import sys
import time

HIST_MAX = 16
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "tests", "history_tests.out")


class QEMU:
    def __init__(self):
        self.proc = subprocess.Popen(
            ["make", "qemu"],
            cwd=ROOT,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        os.set_blocking(self.proc.stdout.fileno(), False)
        self.buf = ""

    def read(self):
        while True:
            try:
                chunk = os.read(self.proc.stdout.fileno(), 4096)
            except BlockingIOError:
                break
            if not chunk:
                break
            self.buf += chunk.decode("utf-8", "replace")

    def wait_for(self, needle, timeout=30):
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.read()
            if needle in self.buf:
                return
            if self.proc.poll() is not None:
                break
            time.sleep(0.05)
        raise SystemExit(f"timeout waiting for {needle!r}\n{self.buf[-2000:]}")

    def send(self, data):
        if isinstance(data, str):
            data = data.encode("utf-8")
        self.proc.stdin.write(data)
        self.proc.stdin.flush()

    def cmd(self, line, timeout=30):
        mark = len(self.buf)
        self.send(line + "\n")
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.read()
            tail = self.buf[mark:]
            shown = line if line else "\n"
            if "$ " in tail.split(shown, 1)[-1] or (line == "" and "$ " in tail):
                return tail.replace("\r", "")
            if self.proc.poll() is not None:
                break
            time.sleep(0.05)
        raise SystemExit(f"timeout after command {line!r}\n{self.buf[-2000:]}")

    def wait_new_prompt(self, timeout=30):
        mark = len(self.buf)
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.read()
            chunk = self.buf[mark:]
            if chunk.endswith("$ ") or chunk.endswith("$"):
                return
            if self.proc.poll() is not None:
                break
            time.sleep(0.05)
        raise SystemExit(f"timeout waiting for new prompt\n{self.buf[-2000:]}")

    def restart_shell(self):
        self.send("\x04")
        self.wait_for("init: starting sh")
        self.wait_new_prompt()

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()


def numbered_lines(text):
    return re.findall(r"(?m)^(\d+) (.*)$", text.replace("\r", ""))


RESULTS = []


def fail(name, expected, actual):
    print(f"FAIL {name}")
    print("expected:")
    print(expected)
    print("actual:")
    print(actual)
    sys.exit(1)


def pass_(name, detail=""):
    RESULTS.append((name, "PASS", detail))
    print(f"PASS {name}")


def expect_hist(name, out, expected):
    got = numbered_lines(out)
    if got != expected:
        fail(name, expected, got)
    pass_(name, str(expected) if expected else "empty")


def main():
    subprocess.run(["make", "-s", "fs.img"], cwd=ROOT, check=True)
    q = QEMU()
    try:
        q.wait_for("$ ")

        # Required: empty, order, full
        expect_hist("T1 empty", q.cmd("history"), [])

        q.cmd("echo one")
        q.cmd("echo two")
        expect_hist(
            "T2 order",
            q.cmd("history"),
            [("1", "echo one"), ("2", "echo two")],
        )

        q.restart_shell()
        for i in range(1, HIST_MAX + 2):
            q.cmd(f"echo n{i}")
        out = q.cmd("history")
        got = numbered_lines(out)
        cmds = [c for _, c in got]
        if len(got) != HIST_MAX:
            fail("T3 full count", HIST_MAX, got)
        if "echo n1" in cmds:
            fail("T3 oldest dropped", "echo n1 gone", cmds)
        if cmds[0] != "echo n2" or cmds[-1] != f"echo n{HIST_MAX + 1}":
            fail("T3 wrap order", f"echo n2 .. echo n{HIST_MAX + 1}", cmds)
        if [n for n, _ in got] != [str(i) for i in range(1, HIST_MAX + 1)]:
            fail("T3 numbering", "1..16", got)
        pass_("T3 full", "16 entries, n1 dropped, n2..n17 kept")

        # Invalid / boundary
        q.restart_shell()
        out = q.cmd("history extra")
        if "history: too many arguments" not in out:
            fail("T4 invalid args", "history: too many arguments", out)
        expect_hist("T4 invalid not stored", q.cmd("history"), [])

        q.restart_shell()
        q.cmd("")
        q.cmd("   ")
        expect_hist("T5 blank ignored", q.cmd("history"), [])

        q.restart_shell()
        q.cmd("  echo spaced")
        expect_hist("T6 leading space", q.cmd("history"), [("1", "echo spaced")])

        q.restart_shell()
        q.cmd("history   ")
        expect_hist("T7 trailing space builtin", q.cmd("history"), [])

        q.restart_shell()
        out = q.cmd("historyx")
        if "exec historyx failed" not in out:
            fail("T8 historyx not builtin", "exec historyx failed", out)
        expect_hist("T8 historyx stored as command", q.cmd("history"), [("1", "historyx")])

        q.restart_shell()
        out = q.cmd("nosuchcmd")
        if "exec nosuchcmd failed" not in out:
            fail("T9 failed exec message", "exec nosuchcmd failed", out)
        expect_hist("T9 failed command stored", q.cmd("history"), [("1", "nosuchcmd")])

        q.restart_shell()
        q.cmd("cd .")
        expect_hist("T10 cd stored", q.cmd("history"), [("1", "cd .")])
        out = q.cmd("cd missingdir")
        if "cannot cd missingdir" not in out:
            fail("T10 bad cd", "cannot cd missingdir", out)
        expect_hist(
            "T10 failed cd stored",
            q.cmd("history"),
            [("1", "cd ."), ("2", "cd missingdir")],
        )

        q.restart_shell()
        q.cmd("echo hi | cat")
        expect_hist("T11 pipeline stored", q.cmd("history"), [("1", "echo hi | cat")])

        q.restart_shell()
        q.cmd("echo redirected > htmp")
        out = q.cmd("cat htmp")
        if "redirected" not in out:
            fail("T12 redirection", "redirected", out)
        expect_hist(
            "T12 redirection stored",
            q.cmd("history"),
            [("1", "echo redirected > htmp"), ("2", "cat htmp")],
        )

        q.restart_shell()
        for i in range(1, HIST_MAX + 1):
            q.cmd(f"echo cap{i}")
        expect_hist(
            "T13 exactly full",
            q.cmd("history"),
            [(str(i), f"echo cap{i}") for i in range(1, HIST_MAX + 1)],
        )

        q.restart_shell()
        for i in range(1, HIST_MAX * 2 + 1):
            q.cmd(f"echo w{i}")
        got = numbered_lines(q.cmd("history"))
        cmds = [c for _, c in got]
        want = [f"echo w{i}" for i in range(HIST_MAX + 1, HIST_MAX * 2 + 1)]
        if cmds != want:
            fail("T14 double wrap", want, cmds)
        pass_("T14 double wrap", "second wrap keeps last 16")

        # Lifetime / isolation
        q.restart_shell()
        q.cmd("echo persist")
        expect_hist("T15 before exit", q.cmd("history"), [("1", "echo persist")])
        q.restart_shell()
        expect_hist("T15 lifetime after restart", q.cmd("history"), [])

        q.restart_shell()
        q.cmd("echo outer")
        # Nested sh: child starts empty; parent keeps its own ring after wait.
        q.cmd("sh")
        expect_hist("T16 nested shell empty", q.cmd("history"), [])
        q.send("\x04")
        q.wait_new_prompt()
        expect_hist("T16 parent history intact", q.cmd("history"), [("1", "echo outer"), ("2", "sh")])

        # Original shell still works
        q.restart_shell()
        out = q.cmd("ls")
        if "README" not in out or "sh" not in out:
            fail("T17 ls regression", "README and sh listed", out)
        out = q.cmd("echo regression")
        if "regression" not in out:
            fail("T17 echo regression", "regression", out)
        pass_("T17 original commands", "ls and echo still work")

        q.restart_shell()
        long_cmd = "echo " + ("a" * 80)
        q.cmd(long_cmd)
        got = numbered_lines(q.cmd("history"))
        if len(got) != 1 or not got[0][1].startswith("echo "):
            fail("T18 long line", "one stored echo line", got)
        pass_("T18 long line", f"stored {len(got[0][1])} chars")

        print("all history tests passed")
        with open(LOG, "w") as f:
            f.write("CS333 Gp-C11 M18 history tests\n")
            for name, status, detail in RESULTS:
                f.write(f"{status} {name}: {detail}\n")
            f.write("all history tests passed\n")
    finally:
        q.stop()


if __name__ == "__main__":
    main()
