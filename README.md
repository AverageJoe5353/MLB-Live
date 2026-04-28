# MLB Live TUI

A small ncurses-based baseball dashboard that reads schedule and linescore data
from the public MLB Stats API.

MLB Live TUI is an independent project and is not affiliated with, endorsed by,
or sponsored by Major League Baseball.

## Welcome
Welcome to MLB-Live TUI!

This program originally started as a personal project so I could 'watch' games from the terminal, but I thought it was cool so I thought I'd make it public. 
I am a computational physicist, not a software developer, so please excuse any blatant software design mistakes. Also, expect some very unhelpful commit messages... 

As this is a side project that I made for myself, it will probably only be updated when I have time and/or when I have a feature idea that I want for myself. If there are changes you'd like to see added quickly, open a pull request and I'll probably be much faster on that front. 


## Features

- Live game scoreboards with inning-by-inning runs, hits, and errors
- Upcoming games and recent final scores
- Standings by league and division
- Team season schedules split into past and upcoming games
- Game detail views with lineups, player lines, venue, weather, and score box

### Games Window: Live, Upcoming, and Recent Games
The main menu shows live scoreboards for active games and information about upcoming or recent games. 
Selecting a game with `Enter` will open a detail view about the game.

<img width="1075" height="615" alt="image" src="https://github.com/user-attachments/assets/cc3c8eb9-5b7e-40d1-8d59-44e588bace25" />

#### Game Detail
In the detail view for a selected game, you can find the lineup cards and player stats. 
Players can be selected from the list to view more information about their in-game performance.

<img width="1075" height="613" alt="image" src="https://github.com/user-attachments/assets/dad54099-3f1c-4cea-b538-9b3ba5123634" />

#### Player Detail
In the player view, you can find a more detailed look at a player's performance in the current game. 

A future update will add overall stats for current and past seasons. 

<img width="1074" height="614" alt="image" src="https://github.com/user-attachments/assets/b1f4617b-582f-4852-b71c-e67cf9554b0c" />

### Standings Menu: League standings and team records
In the standings menu, you find the leage standings and some details about each team's performance.
Selecting a team using `Enter` shows a list of all previous games with their outcomes, and a list of upcoming games. 

<img width="1080" height="616" alt="image" src="https://github.com/user-attachments/assets/f2e85691-b355-4c7b-aa3f-873fd1e7f386" />

#### Team Detail
Selecting a team from the standings menu currently just lists the past and upcoming games.

A future update will add roster information and the ability to select games to view details.

<img width="1079" height="613" alt="image" src="https://github.com/user-attachments/assets/ff4673db-e62b-4617-9e4d-b398986d1e42" />

### Postseason: Brackets, Series, Odds (WIP)
The postseason screen is currently just a placeholder. Before the fall, it will be updated to have the postseason brackets, information about each series, and the odds for each game.

<img width="1078" height="615" alt="image" src="https://github.com/user-attachments/assets/3d9ab46a-b599-4d0b-90fc-a76ffcc424c5" />


## Requirements

- Python 3.10 or newer
- A terminal with curses support
- Internet access to the public MLB Stats API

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

## Planned Updates
- Add seasonal player stats to the player detail view
- Add post season bracket and details
- Add team rosters to team view (20-Man, 40-Man, ILs, etc)
- Add a 'News' tab for trades, injuries, notable events
- Improve TUI layout and controls 

## Known Issues
- Postseason bracket support is currently a placeholder.
- Very small terminal windows may clip dense stat lines.
- Games that have just started or ended might not be shown in the correct tab immediately.
- Known bug where the LA Dodgers keep winning. This is a bug with MLB, not the app. 

## License

MIT License. See `LICENSE` for details.
