"""Sayra CLI: run .sy files or start a REPL. Usage: python -m sayra [file.sy]"""

import sys

from .interpreter import Interpreter
from .lexer import SayraSyntaxError
from .interpreter import SayraRuntimeError


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    output = []
    interp = Interpreter(output=output)
    printed = [0]

    def flush():
        while printed[0] < len(output):
            print(output[printed[0]])
            printed[0] += 1

    try:
        if argv:
            with open(argv[0], encoding="utf-8") as fh:
                interp.run_source(fh.read())
            flush()
        else:
            print("Sayra REPL — Ctrl+C to exit")
            while True:
                try:
                    line = input(">>> ")
                except EOFError:
                    print()
                    break
                if not line.strip() or line.strip().startswith("#"):
                    continue
                interp.run_source(line)
                flush()
    except (SayraSyntaxError, SayraRuntimeError) as exc:
        flush()
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
