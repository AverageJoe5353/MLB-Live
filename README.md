# MLB Live TUI

A small ncurses-based baseball dashboard that reads schedule and linescore data
from the public MLB Stats API.

MLB Live TUI is an independent project and is not affiliated with, endorsed by,
or sponsored by Major League Baseball.

## Features

- Live game scoreboards with inning-by-inning runs, hits, and errors
- Upcoming games and recent final scores
- Standings by league and division
- Team season schedules split into past and upcoming games
- Game detail views with lineups, player lines, venue, weather, and score box

## Requirements

- Python 3.10 or newer
- A terminal with curses support
- Network access to the public MLB Stats API

The app uses only the Python standard library. No third-party packages are
required to run it. Curses support is built in on Linux and macOS; Windows users
may need Windows Terminal, WSL, or another curses-capable environment.

## Run

```bash
python3 mlblive.py
```

You can also install it locally as a console command:

```bash
./install.sh
mlblive
```


## Usage

- `Tab`: move between Games, Standings, and Postseason menus
- Right arrow: move to the next section in the Games menu
- Left arrow: move to the previous section in the Games menu
- Up/down arrows: move through games
- Page Up/Page Down: jump through a section
- Enter: open expanded details for the selected game
- In Standings, Enter opens the selected team's season games
- Esc or Backspace: close expanded details
- `r`: refresh game data
- `q`: quit

The main panel shows live games as scoreboards with abbreviated team names,
score, inning, count, outs, runs, hits, and errors. Upcoming games and recent
final scores are stacked in the side column.

## Development

Run the offline checks before committing changes:

```bash
python3 -m compileall mlblive.py mlblive_app
python3 -m unittest
```

The test suite uses local sample payloads instead of live MLB Stats API calls.

## Project Structure

- `mlblive.py`: small executable entry point
- `mlblive_app/mlb_api.py`: MLB Stats API calls and payload parsing
- `mlblive_app/models.py`: shared data structures
- `mlblive_app/state.py`: section state, refresh behavior, and navigation helpers
- `mlblive_app/formatters.py`: user-facing strings for games and scoreboards
- `mlblive_app/app.py`: curses event loop
- `mlblive_app/tui/layout.py`: terminal layout calculations
- `mlblive_app/tui/style.py`: colors, borders, and spacing constants
- `mlblive_app/tui/renderers.py`: section drawing code
- `mlblive_app/tui/drawing.py`: low-level safe curses drawing helpers

## Known Limitations

- Live data depends on the availability and timing of the public MLB Stats API.
- Submitted pregame lineups are shown when they are present in the game feed.
- Postseason bracket support is currently a placeholder.
- Very small terminal windows may clip dense baseball stat lines.

## License

MIT License. See `LICENSE` for details.
