"""One Docker container per agent.

The container has no network and a read-only file system. The sources are
mounted read only at /src. The only writable place is /tmp, mounted noexec,
so the agent can search and read but cannot build and run the program under
analysis. The container is removed when the agent is done.
"""

import shlex
import subprocess

MAX_OUTPUT = 8000  # characters of tool output handed back to the model
LABEL = "uaf-agent"


class Sandbox:
    def __init__(self, image, source_dir, name, memory="1g", cpus="1"):
        self.image = image
        self.source_dir = str(source_dir)
        self.name = name
        self.memory = memory
        self.cpus = cpus

    def __enter__(self):
        subprocess.run(["docker", "rm", "-f", self.name],
                       capture_output=True)
        subprocess.run([
            "docker", "run", "-d", "--rm", "--name", self.name,
            "--label", LABEL, "--network", "none", "--read-only",
            "--memory", self.memory, "--cpus", self.cpus,
            "--pids-limit", "256", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--user", "65534:65534",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
            "-v", self.source_dir + ":/src:ro", "-w", "/src",
            self.image, "sleep", "infinity"],
            check=True, capture_output=True)
        return self

    def __exit__(self, *exc):
        subprocess.run(["docker", "rm", "-f", self.name],
                       capture_output=True)
        return False

    def run(self, command, timeout=20):
        """Run a shell command in the sandbox and return its output."""
        try:
            done = subprocess.run(
                ["docker", "exec", "-e", "HOME=/tmp", self.name, "timeout",
                 "-k", "2", str(timeout), "sh", "-c", command],
                capture_output=True, timeout=timeout + 15)
        except subprocess.TimeoutExpired:
            return "error: the command timed out"
        text = done.stdout.decode(errors="replace")
        errors = done.stderr.decode(errors="replace")
        if errors.strip():
            text += ("\n" if text else "") + errors
        if done.returncode == 124:
            text += "\nerror: the command timed out after %d s" % timeout
        return clip(text) or "(no output, exit status %d)" % done.returncode

    def read_file(self, path, start, end):
        start = max(1, int(start))
        end = max(start, min(int(end), start + 399))
        return self.run(
            "awk -v s=%d -v e=%d 'NR >= s && NR <= e "
            "{ printf \"%%d\\t%%s\\n\", NR, $0 }' %s"
            % (start, end, shlex.quote(path)))

    def search(self, pattern, path):
        return self.run(
            "grep -rnIE -- %s %s | head -n 80"
            % (shlex.quote(pattern), shlex.quote(path or ".")))


def clip(text):
    if len(text) <= MAX_OUTPUT:
        return text
    return text[:MAX_OUTPUT] + "\n... output cut at %d characters" \
        % MAX_OUTPUT
