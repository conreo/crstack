# Quickstart

Summarise the sample feed as JSON:

```console
$ python3 -m app.cli sample/feed.txt --format json
{"items": 4, "newest": ["Harbour bridge reopens", "Council passes budget", "Ferry timetable changes"]}
```

Plain text is the default:

```console
$ python3 -m app.cli sample/feed.txt
4 items; newest: Harbour bridge reopens; Council passes budget; Ferry timetable changes
```
