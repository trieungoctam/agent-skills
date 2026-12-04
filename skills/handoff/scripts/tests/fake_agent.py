"""A fake agent CLI for tests. Usage: fake_agent.py <behaviour> [prompt]. Prompt may also come on stdin."""
import os
import subprocess
import sys
import time

behaviour = sys.argv[1]
prompt = sys.argv[2] if len(sys.argv) > 2 else sys.stdin.read()
if behaviour == "ok":
    print("pong:" + prompt.strip())
elif behaviour == "fail":
    print("Error: not logged in", file=sys.stderr)
    sys.exit(1)
elif behaviour == "write-fail":
    with open("dirty.txt", "w") as fh:
        fh.write("partial work\n")
    sys.exit(1)
elif behaviour == "hang":
    child = subprocess.Popen(["sleep", "300"])
    with open(os.environ["FAKE_PIDFILE"], "w") as fh:
        fh.write(str(child.pid))
    time.sleep(300)
elif behaviour == "leak":
    child = subprocess.Popen(["sleep", "300"])
    with open(os.environ["FAKE_PIDFILE"], "w") as fh:
        fh.write(str(child.pid))
    print("done")
elif behaviour == "empty":
    sys.exit(0)
