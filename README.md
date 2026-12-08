# PyOsX
    Python mini-shell

PyOsX is a small Unix-style shell written in Python for the Operating Systems course. It runs on Linux and Ubuntu under WSL and uses only Python's standard library.

## Included features

- Interactive prompt: `pyosx>` and script mode (`./code/pyosx file.pyosx`).
- Built-ins: `go`, `quit`, `path`, `say`, `info`, `past`, `osinfo`, `export`, and `jobs`.
- External aliases: `list` → `ls`, `show` → `cat`, `copy` → `cp`, `move` → `mv`, `del` → `rm`, `newdir` → `mkdir`, and `newfile` → `touch`.
- Redirections: `>`, `>>`, and `<`.
- Pipelines using the assignment's custom operator `->`.
- Background execution using `&`, background PID `$!`, and completed-job reaping using `SIGCHLD`.
- Variables: `NAME=value`, `$NAME`, `${NAME}`, `$?`, `$!`, and `export`.
- Command substitution: `$(command)` and `` `command` ``.
- Startup configuration from `~/.opshrc`, persistent history in `~/.opsh_history`, and readline tab completion.
- Script blocks: `if` / `then` / `else` / `fi`, `for` / `in` / `do` / `done`, and `while` / `do` / `done`.

## Requirements

- Linux or Ubuntu on WSL.
- Python 3.10 or newer.
- No third-party Python packages are needed.

## Run from the project root

```bash
chmod +x code/pyosx
./code/pyosx
```

To execute a script:

```bash
./code/pyosx examples/demo.pyosx
```

You can also run it without the executable bit:

```bash
python3 code/pyosx
```

## Run the tests

```bash
cd code
python3 -m unittest discover -s tests -v
```

The accompanying REPORT.pdf contains a concise technical report. GUIDE.txt is the detailed execution and defense guide.

The test suite checks parsing, aliases, shell state, variable expansion, execution, redirections, pipelines, background jobs, and script blocks.

## Quick demo

At the `pyosx>` prompt, try:

```text
list
path
go ..
path
say hello > f.txt
show f.txt
show f.txt -> wc -l
sleep 2 &
say last background PID is $!
false
say previous exit status is $?
osinfo
quit
```

## Script syntax

Blocks use a deliberately small syntax. `then` and `do` are on their own lines:

```text
if test -f f.txt
then
    say file exists
else
    say file is missing
fi

for file in a.txt b.txt
 do
    say processing $file
 done

while false
 do
    say this will not run
 done
```

Commands inside blocks are normal PyOsX command lines. A condition is true when its command returns status `0`.

## Important design decisions

- `go` and `quit` run in the shell process. A child process cannot change its parent's current directory or terminate the parent shell.
- External commands run in a forked child. The child calls `execvpe`; the parent waits and converts the wait status into a shell-style status.
- A pipeline with N commands creates N−1 pipes. Each child duplicates the needed pipe end onto standard input/output and closes unused file descriptors.
- Built-ins in pipelines run in child processes, so `go` inside a pipeline does not change the interactive shell's directory.
- The parent restores file descriptors after a redirected built-in. Children can apply redirections directly before executing a program.

For detailed terminal instructions, module explanations, system-call notes, test guidance, and defense preparation, read [`GUIDE.txt`](GUIDE.txt). The concise project report is [`REPORT.pdf`](REPORT.pdf), with an editable text draft in [`REPORT.txt`](REPORT.txt).
