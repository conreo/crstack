# intparse

One module, no dependencies. It turns a string into an `int` or raises
`IntParseError`; it does not read files, open sockets, or log.

Callers today:

- the API gateway, for numeric query parameters and string-typed JSON fields
  (`limit`, `offset`, `port`, `amount_minor`) taken straight from client requests
- the config loader, for values from operator-written `.ini` files

    python3 -m unittest test_intparse
