################################################################
# nba-schedule.py - Lists NBA games for a specified team using the ESPN API.
# Inputs:
#   --list                    List all 30 NBA teams and their IDs.
#   --team-id <id>            Team ID (required for game lookup).
#   --days-future <n>         Days ahead to include (default: 3). 0=none.
#   --days-past <n>           Days back to include (default: 0).
#                               1=today+yesterday, 2=today+prior 2 days, etc.
# Output result: JSON array of game objects sorted by date ascending.
#   Each object: team, opponent, location (home|away), datetime, result.
#   result is empty for future games; includes score and (W) for completed.
# Examples:
#   python3 nba-schedule.py --list
#   python3 nba-schedule.py --team-id 9
#   python3 nba-schedule.py --team-id 9 --days-future 5 --days-past 1
# 03/2026 Created: HighDesertHacker - https://github.com/highdeserthacker
################################################################
import argparse
import json
import sys
from datetime import date, datetime, timedelta
import requests

################################################################
ESPN_URL= "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
NBA_TEAM_COUNT= 30
NBA_MAX_TEAM_ID= 100                  # standard teams have IDs well below this
LIST_CHUNK_DAYS= 7                    # days per API call in --list


################################################################
def FetchScoreboard(StartDate, EndDate) :
  DateStr= f"{StartDate.strftime('%Y%m%d')}-{EndDate.strftime('%Y%m%d')}"
  Resp= requests.get(ESPN_URL, params={"dates": DateStr})
  Resp.raise_for_status()
  return Resp.json().get("events", [])
# FetchScoreboard


################################################################
def FetchScoreboardChunked(StartDate, EndDate, ChunkDays=LIST_CHUNK_DAYS) :
  AllEvents= []
  Current= StartDate
  while Current <= EndDate :
    ChunkEnd= min(Current + timedelta(days=ChunkDays - 1), EndDate)
    AllEvents.extend(FetchScoreboard(Current, ChunkEnd))
    Current= ChunkEnd + timedelta(days=1)
  return AllEvents
# FetchScoreboardChunked


################################################################
def FormatDatetime(UtcStr) :
  Dt= datetime.fromisoformat(UtcStr.replace("Z", "+00:00"))
  LocalDt= Dt.astimezone()
  return LocalDt.strftime("%a %b %-d, %-I:%M %p %Z")
# FormatDatetime


################################################################
def FormatResult(Competition, TeamId) :
  Completed= Competition.get("status", {}).get("type", {}).get("completed", False)
  if not Completed :
    return ""
  Competitors= Competition.get("competitors", [])
  OurTeam= None
  OppTeam= None
  for C in Competitors :
    if C.get("team", {}).get("id") == str(TeamId) :
      OurTeam= C
    else :
      OppTeam= C
  if not OurTeam or not OppTeam :
    return ""
  OurName= OurTeam["team"]["displayName"]
  OppName= OppTeam["team"]["displayName"]
  OurScore= int(float(OurTeam.get("score", 0)))
  OppScore= int(float(OppTeam.get("score", 0)))
  OurWin= OurTeam.get("winner", False)
  OppWin= OppTeam.get("winner", False)
  OurLabel= f"{OurName} (W)" if OurWin else OurName
  OppLabel= f"{OppName} (W)" if OppWin else OppName
  return f"{OurLabel} {OurScore}, {OppLabel} {OppScore}"
# FormatResult


################################################################
def BuildGameObject(Competition, TeamId) :
  Competitors= Competition.get("competitors", [])
  OurTeam= None
  OppTeam= None
  for C in Competitors :
    if C.get("team", {}).get("id") == str(TeamId) :
      OurTeam= C
    else :
      OppTeam= C
  if not OurTeam or not OppTeam :
    return None
  return {
    "team":     OurTeam["team"]["displayName"],
    "opponent": OppTeam["team"]["displayName"],
    "location": OurTeam.get("homeAway", ""),
    "datetime": FormatDatetime(Competition["date"]),
    "result":   FormatResult(Competition, TeamId)
  }
# BuildGameObject


################################################################
def GetGames(TeamId, DaysFuture, DaysPast) :
  if DaysFuture <= 0 and DaysPast <= 0 :
    return []
  Today= date.today()
  # Compute API query range, expand 1 day each side for UTC boundary safety
  QueryStart= (Today - timedelta(days=DaysPast) if DaysPast > 0 else Today) \
              - timedelta(days=1)
  QueryEnd= (Today + timedelta(days=DaysFuture - 1) if DaysFuture > 0 else Today) \
            + timedelta(days=1)
  Events= FetchScoreboard(QueryStart, QueryEnd)
  Games= []
  for Event in Events :
    for Competition in Event.get("competitions", []) :
      Competitors= Competition.get("competitors", [])
      TeamIds= [C.get("team", {}).get("id") for C in Competitors]
      if str(TeamId) not in TeamIds :
        continue
      GameDt= datetime.fromisoformat(Competition["date"].replace("Z", "+00:00"))
      GameLocalDate= GameDt.astimezone().date()
      Completed= Competition.get("status", {}).get("type", {}).get("completed", False)
      InWindow= False
      if Completed and DaysPast > 0 :
        PastStart= Today - timedelta(days=DaysPast)
        if PastStart <= GameLocalDate <= Today :
          InWindow= True
      if not Completed and DaysFuture > 0 :
        FutureEnd= Today + timedelta(days=DaysFuture - 1)
        if Today <= GameLocalDate <= FutureEnd :
          InWindow= True
      if not InWindow :
        continue
      Obj= BuildGameObject(Competition, TeamId)
      if Obj :
        Games.append((GameDt, Obj))
  Games.sort(key=lambda G: G[0])
  return [G[1] for G in Games]
# GetGames


################################################################
def ListTeams() :
  Today= date.today()
  SeasonYear= Today.year if Today.month >= 11 else Today.year - 1
  NovStart= date(SeasonYear, 11, 1)
  DecEnd= date(SeasonYear, 12, 31)
  Events= FetchScoreboardChunked(NovStart, DecEnd)
  Teams= {}
  for Event in Events :
    for Competition in Event.get("competitions", []) :
      for Competitor in Competition.get("competitors", []) :
        TeamObj= Competitor.get("team", {})
        TeamId= TeamObj.get("id")
        TeamName= TeamObj.get("displayName")
        if TeamId and TeamName and int(TeamId) < NBA_MAX_TEAM_ID :
          Teams[TeamId]= TeamName
  if len(Teams) < NBA_TEAM_COUNT :
    print(
      f"Warning: only found {len(Teams)} teams (expected {NBA_TEAM_COUNT}).",
      file=sys.stderr
    )
  for Name, Id in sorted((V, K) for K, V in Teams.items()) :
    print(f"{Name}: {Id}")
# ListTeams


################################################################
def Main() :
  Parser= argparse.ArgumentParser(description="NBA game schedule lookup")
  Parser.add_argument("--list", action="store_true",
                      help="List all NBA teams and their IDs")
  Parser.add_argument("--next-games", action="store_true",
                      help="Show upcoming/past games for a team (default)")
  Parser.add_argument("--team-id", type=int,
                      help="Team ID (required for game lookup)")
  Parser.add_argument("--days-future", type=int, default=3,
                      help="Days ahead to include (default: 3, 0=none)")
  Parser.add_argument("--days-past", type=int, default=0,
                      help="Days back to include (default: 0)")
  Args= Parser.parse_args()
  if Args.list :
    ListTeams()
    return
  if Args.team_id is None :
    Parser.error("--team-id is required for game lookup")
  DaysFuture= max(Args.days_future, 0)
  DaysPast= max(Args.days_past, 0)
  Games= GetGames(Args.team_id, DaysFuture, DaysPast)
  print(json.dumps(Games, indent=2))
# Main


################################################################
if __name__ == "__main__" :
  Main()
