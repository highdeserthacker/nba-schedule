# nba-schedule

A Python CLI tool that queries the ESPN NBA Scoreboard API to list upcoming and recent games for a specified team.
I use this with OpenClaw, combined with a Skill definition, to make recent scores and upcoming games part of my daily brief.

## Requirements

- Python 3
- `requests` library

```bash
pip install -r requirements.txt
```

## Usage

### List all NBA teams and their IDs

```bash
python3 nba-schedule.py --list
```

Outputs each team and its ID, e.g. `Golden State Warriors: 9`. Use the ID with `--team-id`.

### Look up games for a team

```bash
python3 nba-schedule.py --team-id <id> [--days-future <n>] [--days-past <n>]
```

**Arguments:**

| Argument | Default | Description |
|---|---|---|
| `--team-id` | *(required)* | Team ID from `--list` |
| `--days-future` | `3` | Days ahead to include (0 = none) |
| `--days-past` | `0` | Days back to include (1 = today + yesterday, etc.) |

## Output

JSON array sorted by date ascending. Each object:

```json
{
  "team": "Golden State Warriors",
  "opponent": "Los Angeles Lakers",
  "location": "home",
  "datetime": "Wed Mar 25, 7:00 PM PST",
  "result": "Golden State Warriors (W) 98, Los Angeles Lakers 96"
}
```

- `location` is `home` or `away`
- `result` is an empty string for future/unplayed games
- Datetimes are in the local timezone of the host machine

## Examples

```bash
# List all teams
python3 nba-schedule.py --list

# Next 3 games for Golden State (default window)
python3 nba-schedule.py --team-id 9

# Next 5 games plus yesterday's result
python3 nba-schedule.py --team-id 9 --days-future 5 --days-past 1
```

## Data Source

Uses the public ESPN NBA Scoreboard API - no API key required.

## Author

[HighDesertHacker](https://github.com/highdeserthacker)

## License

[MIT License](https://opensource.org/licenses/MIT)
