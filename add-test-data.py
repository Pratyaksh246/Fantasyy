#!/usr/bin/env python3
import sqlite3
import json
from datetime import datetime, timedelta
import uuid

# Connect to the SQLite database
conn = sqlite3.connect('/Users/pratyakshinani/Downloads/Fantasy/backend/fantasy_football.db')
cursor = conn.cursor()

# Test teams data
teams = [
    ("1", "Arsenal", "ARS", "Premier League"),
    ("2", "Liverpool", "LIV", "Premier League"), 
    ("3", "Manchester City", "MCI", "Premier League"),
    ("4", "Chelsea", "CHE", "Premier League"),
]

# Test players data
players = [
    ("1", "Bukayo Saka", "1", "FWD", 85.0, 82.5, -0.029, 1.2, 0.15),
    ("2", "Mohamed Salah", "2", "FWD", 120.0, 125.0, 0.042, 1.4, 0.35),
    ("3", "Erling Haaland", "3", "FWD", 140.0, 135.0, -0.036, 1.3, 0.28),
    ("4", "Reece James", "4", "DEF", 65.0, 68.0, 0.046, 0.9, 0.12),
    ("5", "Kevin De Bruyne", "3", "MID", 95.0, 92.0, -0.032, 1.1, 0.22),
    ("6", "Virgil van Dijk", "2", "DEF", 75.0, 78.0, 0.040, 1.0, 0.18),
    ("7", "Gabriel Jesus", "1", "FWD", 70.0, 65.0, -0.071, 0.8, 0.08),
    ("8", "Thiago Silva", "4", "DEF", 55.0, 58.0, 0.055, 0.7, 0.05),
]

print("Adding test teams...")
for team_data in teams:
    team_id = str(uuid.uuid4())
    cursor.execute("""
        INSERT OR REPLACE INTO teams (id, external_id, name, short_name, league, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (team_id, team_data[0], team_data[1], team_data[2], team_data[3], 
          datetime.utcnow().isoformat(), datetime.utcnow().isoformat()))

print("Adding test players...")
for player_data in players:
    # Get team ID
    cursor.execute("SELECT id FROM teams WHERE external_id = ?", (player_data[2],))
    team_result = cursor.fetchone()
    if team_result:
        team_id = team_result[0]
        player_id = str(uuid.uuid4())
        
        # Create season stats
        season_stats = {
            "games": 10,
            "minutes": 800,
            "goals": 5 if player_data[3] == "FWD" else (2 if player_data[3] == "MID" else 1),
            "assists": 3 if player_data[3] == "MID" else (2 if player_data[3] == "FWD" else 1),
            "clean_sheets": 5 if player_data[3] == "DEF" else 0,
            "saves": 0,
            "yellow_cards": 2,
            "red_cards": 0,
            "own_goals": 0,
            "penalties_missed": 0,
            "penalties_saved": 0,
            "total_points": 65
        }
        
        cursor.execute("""
            INSERT OR REPLACE INTO players 
            (id, external_id, name, team_id, position, base_price, current_market_price, 
             current_index_price, current_basis, form_multiplier, z_score, streak, 
             rolling_average, current_ownership, popularity_factor, season_stats, 
             is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            player_id, player_data[0], player_data[1], team_id, player_data[3],
            player_data[4], player_data[5], player_data[5], player_data[6], player_data[7],
            0.5, 2, 8.5, player_data[8], 1.0, json.dumps(season_stats), True,
            datetime.utcnow().isoformat(), datetime.utcnow().isoformat()
        ))

# Add a test round
round_id = str(uuid.uuid4())
lock_time = datetime.utcnow() + timedelta(hours=2)
claim_end_time = datetime.utcnow() + timedelta(hours=24)

cursor.execute("""
    INSERT OR REPLACE INTO rounds 
    (id, gameweek, season, status, lock_timestamp, claim_end_timestamp, 
     entry_fee, protocol_fee_rate, total_entries, prize_pot_usd, protocol_revenue,
     total_participants, created_at, updated_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
""", (
    round_id, 15, "2024-25", "OPEN", 
    lock_time.isoformat(),
    claim_end_time.isoformat(),
    10.0, 0.03, 0, 0.0, 0.0, 0,
    datetime.utcnow().isoformat(), datetime.utcnow().isoformat()
))

conn.commit()
conn.close()

print("✅ Test data added successfully!")
print("📊 Added:", len(teams), "teams and", len(players), "players")
print("🏆 Added test round for Gameweek 15")