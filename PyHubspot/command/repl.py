from PyHubspot.command.query import Query
from PyHubspot.command.query_engine import QueryEngine
from PyHubspot.command.output import print_output


def start_repl():
    """
    Simple REPL for interactive querying.

    Commands:
        :help   - show help
        :exit   - exit shell
        :quit   - exit shell
    """
    parser = Query()
    engine = QueryEngine()

    print("HubSpot CLI REPL")
    print("Type queries using the custom DSL, or :help, :exit")
    buffer = []

    while True:
        prompt = "hs> " if not buffer else "... "
        try:
            line = input(prompt)
        except (EOFError, KeyboardInterrupt):
            print()
            break

        stripped = line.strip()

        if not buffer and stripped.startswith(":"):
            cmd = stripped[1:].lower()
            if cmd in ("exit", "quit"):
                break
            elif cmd == "help":
                print("Enter multi-line queries; blank line to execute.")
                print("Commands:")
                print("  :help  - show this help")
                print("  :exit  - exit shell")
                print("  :quit  - exit shell")
            else:
                print(f"Unknown command: {stripped}")
            continue

        if stripped == "" and buffer:
            # Execute accumulated query
            query_text = "\n".join(buffer)
            buffer = []
            try:
                parsed = parser.parse(query_text)
                result = engine.execute(parsed)
                print_output(result, format="table")
            except Exception as e:
                print(f"Error: {e}")
            continue

        if stripped == "" and not buffer:
            continue

        buffer.append(line)
