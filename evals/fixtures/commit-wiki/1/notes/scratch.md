# scratch (ines)

Nov 2. Storage: sqlite, WAL on. The JSON file was eating writes whenever sync and the UI
both saved. Not running postgres on a phone.

Nov 9. Ids are now made on the device (ms clock + random bits, hex). AUTOINCREMENT can't
work offline, both phones handed out id 1.

Nov 12. test_created_day is green on the build box and red for Yuki in Tokyo. Lost most of
the afternoon. Forced TZ=UTC in run_tests.sh.

Nov 16. Sync currently polls every 30 s. Websockets: no, the proxy kills idle connections
at 60 s.

Nov 24. The TZ thing AGAIN. I rewrote run_tests.sh yesterday and dropped the export, Yuki's
run went red, another hour gone. Output is in logs/test-2026-11-24.log. Put the export back.

TODO write these up somewhere proper before I forget why.
