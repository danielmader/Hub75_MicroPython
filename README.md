# Hub75MicroPython
Library for ESP32 MicroPython to drive an LED matrix using the Hub75 protocol.

Details here -> https://notes.benjemmett.com/archives/114

## Setup
This project is based on the Hub75 Blaster PCB from this Hackerbox (https://hackerboxes.com/collections/past-hackerboxes/products/hackerbox-0065-realtime).
It can easily be reconfigured to use custom pins with the Hub75SpiConfiguration class. 

The default pins fit the classic ESP32 only. If a configured pin does not
exist on the chip (for example GPIO22 on an ESP32-S3, GPIO18 on an ESP8266),
`Hub75Spi` prints the missing pins and disables the display:
`display_data()` then only waits 10 ms. A panel that is not connected cannot
be detected, because all HUB75 pins are outputs.

## SPI Implementation
This library uses software SPI to shift in the pixel data. It uses six separate SPI channels, two for each color, one for the top half and one for the bottom half. 
Normally with Hub75, all six channels would be shifted in simultaneously and two row would be shown at a time with three colors each.
I tried to take that approach using GPIO bitbanging, however it was too slow and the display flickered quite a bit. 
SPI is able to shift in data much quicker, however each row and color channel are illuminated individually as follows. 
1. Shift in first row red data, disable output, latch data, enable output
1. Shift in first row green data, disable output, latch data, enable output
1. Shift in first row blue data, disable output, latch data, enable output
1. Shift in second row red data, disable output, latch data, enable output
1. Shift in second row green data, disable output, latch data, enable output
1. Shift in second row blue data, disable output, latch data, enable output

...


1. Shift in last row red data, disable output, latch data, enable output
1. Shift in last row green data, disable output, latch data, enable output
1. Shift in last row blue data, disable output, latch data, enable output

The SPI approach also has drawbacks, for example the picture is a bit dim normally. 
This can be improved by increasing the illumination time on each row, however that will reduce the framerate and may cause filcker.

## Color Mapping
This library supports 3-bit color. Pixel values can be set individually with `set_pixel_value(row, col, value)` or as a group with `set_pixels(top, left, image)`. Where `value` is a bitmapped value as shown in the table below, and `image` is a 2d list of bitmapped values. 

| Color | Binary Value | Decimal Value |
|-------|--------------|--------------|
| Black   | 0b000 | 0 |
| Blue    | 0b001 | 1 |
| Green   | 0b010 | 2 |
| Cyan    | 0b011 | 3 |
| Red     | 0b100 | 4 |
| Magenta | 0b101 | 5 |
| Yellow  | 0b110 | 6 |
| White   | 0b111 | 7 |

## Example
This example displays the Python logo imported from logo.py.
````
import hub75
import matrixdata
from logo import logo

ROW_SIZE = 32
COL_SIZE = 64

config = hub75.Hub75SpiConfiguration()
matrix = matrixdata.MatrixData(ROW_SIZE, COL_SIZE)
hub75spi = hub75.Hub75Spi(matrix, config)

# Show Python Logo
matrix.set_pixels(0, 16, logo)

while True:
    hub75spi.display_data()
````


## Installation (host)

This fork is a [uv](https://docs.astral.sh/uv/) project. You need `uv` on the
host; it gets Python 3.11 itself if needed (`.python-version`).

    uv sync                       ## creates .venv from pyproject.toml + uv.lock
    ./scripts/update-typeshed.sh  ## builds .typeshed/ for ty from the stubs

`uv sync` installs the locked versions of the dev tools: the MicroPython stubs
(`micropython-esp32-stubs`), the checkers `basedpyright` and `ty`, the linter
`ruff`, `mpremote` and `esptool` for the board, and numpy/opencv for the
host-side `Utilities/ImageTo3BitList.py` script. Run every tool with
`uv run <tool>`; there is no venv to activate.

Update the tools:

    uv sync --upgrade             ## or: uv sync --upgrade-package <name>
    ./scripts/update-typeshed.sh  ## after every update of the stubs

## Flash MicroPython onto the ESP32 (once)

Download the firmware `.bin` for the chip, then erase the flash and write the
firmware. The offset depends on the chip:

| Chip | Firmware | Offset |
|------|----------|--------|
| ESP32 (ESP-WROOM-32) | [ESP32_GENERIC](https://micropython.org/download/ESP32_GENERIC/) | `0x1000` |
| ESP32-S3 | [ESP32_GENERIC_S3](https://micropython.org/download/ESP32_GENERIC_S3/) | `0` |
| ESP8266 (NodeMCU v3) | [ESP8266_GENERIC](https://micropython.org/download/ESP8266_GENERIC/) | `0`, plus `--flash-size detect` |

    uv run mpremote devs          ## shows the serial port, e.g. /dev/ttyUSB0
    uv run esptool --port /dev/ttyUSB0 erase-flash
    uv run esptool --port /dev/ttyUSB0 --baud 460800 write-flash 0x1000 ESP32_GENERIC-<date>-<version>.bin
    uv run esptool --port /dev/ttyUSB0 --baud 460800 write-flash --flash-size detect 0 ESP8266_GENERIC-<date>-<version>.bin

If esptool cannot connect, put the board into download mode: hold BOOT,
press and release RESET, release BOOT.

## Write the code to the board

All modules in `src/`, including the examples `main_*.py`, go flat into the
root of the board's file system. `src/main.py` (bouncing planets) starts after
every reset.

    uv run mpremote connect /dev/ttyUSB0 cp src/*.py : + reset

Without `connect`, mpremote uses the first serial port it finds. The shortcut
`u0` means `connect /dev/ttyUSB0` (`a0` is `/dev/ttyACM0`).

Other useful commands:

    uv run mpremote ls                    ## list the files on the board
    uv run mpremote rm :main_whale.py     ## delete a file
    uv run mpremote cp :main.py main.py   ## copy a file back to the host

## Run code

mpremote stops a running program with Ctrl-C before it runs a command.

    uv run mpremote reset                   ## hard reset: runs main.py
    uv run mpremote run src/main_whale.py   ## runs a script from the host without copying it
    uv run mpremote repl                    ## interactive REPL, exit with Ctrl-] or Ctrl-x

`run` sends only the script; the modules it imports must already be on the
board. To test changes without copying, mount `src/` on the board. mpremote
mounts it at `/remote`, makes it the current directory and opens the REPL.
Import the script there, stop it with Ctrl-C:

    uv run mpremote mount src
    >>> import main_animation

`board_test.ipynb` goes through these steps on real boards, cell by cell, and
checks the output (how to use: its first cell).

### Alternative: pyboard.py

[pyboard.py](https://docs.micropython.org/en/latest/reference/pyboard.py.html)
is a single script from the MicroPython repository, not a PyPI package.
Download `tools/pyboard.py` from
[github.com/micropython/micropython](https://github.com/micropython/micropython/blob/master/tools/pyboard.py).
It needs only pyserial, which `uv sync` already installs:

    uv run python pyboard.py --device /dev/ttyUSB0 -f cp src/hub75.py :   ## copy a file
    uv run python pyboard.py --device /dev/ttyUSB0 src/main.py            ## run a script from the host

## Development: linting & type checking

    uv run basedpyright           ## config: pyrightconfig.json
    uv run ty check               ## config: pyproject.toml [tool.ty]
    uv run ruff check src test Utilities
    uv run python -m unittest test/test_matrixdata.py test/test_hub75.py

Notes:

* Only `src/` (the device library) is type-checked. `test/` and `Utilities/`
  are host-side CPython scripts (unittest, argparse, os.path, cv2) which would
  clash with the MicroPython-flavored typeshed; ruff lints them all.
* `.typeshed/` is generated: re-run `./scripts/update-typeshed.sh` after
  every update of `micropython-esp32-stubs`.
* VSCode: with the Pylance and/or ty extensions, add to the workspace settings:

      "settings": {
          "python.defaultInterpreterPath": "${workspaceFolder}/.venv/bin/python",
          "ty.importStrategy": "fromEnvironment",
          "basedpyright.importStrategy": "fromEnvironment"
      }
