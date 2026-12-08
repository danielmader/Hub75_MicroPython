# Status

## Test `testing` on the boards before the merge into `main` (open, 2026-12-08)

`testing` changes the host setup (uv instead of `requirements.txt`) and the
README. The working tree adds, not yet committed: a configured pin that the
chip does not have disables the display instead of stopping the program
(`src/hub75.py`, test in `test/test_hub75.py`), and the notebook
`board_test.ipynb` with its kernel `ipykernel` in the dev dependencies.
`pyrightconfig.json` no longer sets `stubPath`: with `ipykernel`,
`typing_extensions.py` lands in site-packages and hid the stdlib stubs.

Checked on the host (2026-12-08): unittest, basedpyright, ty and ruff pass. A
run with fake MicroPython modules (ESP32, ESP32-S3, ESP8266, nothing
connected) no longer stops; before the change it stopped on the ESP32-S3
(`invalid pin`) and on the ESP8266 (`frequency can only be either 80Mhz or
160MHz`). Mad ran the unit tests on 2026-12-08: 9 tests OK. Not yet checked: real
boards.

The steps and their checks are in `board_test.ipynb`: run it cell by cell
(how to use: its first cell). Its last cell lists the results; paste them
into the chat.

### After the test

Report the results (the summary of the notebook). Then Claude commits
the changes on `testing` and opens the pull request `testing` → `main`.
