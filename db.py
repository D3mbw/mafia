import sqlite3
from random import shuffle


def get_all_allive():
    con = sqlite3.connect('db.db')
    cur = con.cursor()
    sql = 'SELECT player_id, role FROM players WHERE dead = 0'
    cur.execute(sql)
    data = cur.fetchall()
    con.close()
    return data

def get_players_roles():
    con = sqlite3.connect('db.db')
    cur = con.cursor()
    sql = 'SELECT player_id, role FROM players'
    cur.execute(sql)
    data = cur.fetchall()
    con.close()
    return data

def set_roles(players): 
    game_roles = ['citizen'] * players
    mafias = int(players * 0.5)
    for i in range(mafias):
        game_roles[i] = 'mafia'
    shuffle(game_roles)

    con = sqlite3.connect('db.db')
    cur = con.cursor()
    sql = 'SELECT player_id FROM players'
    cur.execute(sql)
    data = cur.fetchall()
    data = [row[0] for row in data]

    for role, player_id in zip(game_roles, data):
        sql = f"UPDATE players SET role = '{role}' WHERE player_id = {player_id};"
        cur.execute(sql)
    con.commit()
    con.close()

def insert_player(player_id, username):
    con = sqlite3.connect('db.db')
    cur = con.cursor()
    sql = '''INSERT INTO players (player_id, username, dead)
             VALUES(?, ?, 0);'''
    cur.execute(sql, (player_id, str(username)))
    con.commit()
    con.close()

def players_amount():
    con = sqlite3.connect('db.db')
    cur = con.cursor()
    sql = 'SELECT * FROM players;'
    cur.execute(sql)
    data = cur.fetchall()
    con.close()
    return len(data)

def get_mafia_usernames():
    con = sqlite3.connect('db.db')
    cur = con.cursor()
    sql = 'SELECT username FROM players WHERE role = "mafia";'
    cur.execute(sql)
    data = cur.fetchall()
    con.close()
    names = ''
    for row in data:
        if row[0]:
            names += f'@{row[0]}\n'
    return names

def vote(type_vote, username, player_id):
    con = sqlite3.connect('db.db')
    cur = con.cursor()
    sql = '''SELECT username FROM players
              WHERE player_id = ?
              AND dead = 0
              AND voted = 0;'''
    cur.execute(sql, (player_id,))
    can_vote = cur.fetchone()
    
    if type_vote == "citizen_vote":
        cur.execute('UPDATE players SET citizen_vote = citizen_vote + 1 WHERE username = ?', (username,))
    else:
        cur.execute('UPDATE players SET mafia_vote = mafia_vote + 1 WHERE username = ?', (username,))

    if can_vote:
        sql = '''UPDATE players
                 SET voted = 1
                 WHERE player_id = ?;'''
        cur.execute(sql, (player_id,))
        con.commit()
        con.close()
        return True
    con.close()

def mafia_kill():
    con = sqlite3.connect('db.db')
    cur = con.cursor()
    
    cur.execute('SELECT MAX(mafia_vote) FROM players')
    max_votes = cur.fetchone()[0]
    
    cur.execute(
        "SELECT COUNT(*) FROM players WHERE dead = 0 and role = 'mafia'")
    mafia_alive = cur.fetchone()[0]
    username_killed = 'никого'
    
    if max_votes == mafia_alive:
        cur.execute(f'SELECT username FROM players WHERE mafia_vote = {max_votes}')
        username_killed = cur.fetchone()[0]
        
        cur.execute(f"UPDATE players SET dead = 1 WHERE username = '{username_killed}' ")
        con.commit()
    con.close()
    return username_killed

def citizens_kill():
    con = sqlite3.connect('db.db')
    cur = con.cursor()
    cur.execute('SELECT MAX(citizen_vote) FROM players')
    max_votes = cur.fetchone()[0]
    cur.execute(f'SELECT COUNT(*) FROM players WHERE citizen_vote = {max_votes}')
    max_votes_count = cur.fetchone()[0]
    username_killed = 'никого'
    if max_votes_count == 1:
        cur.execute(f'SELECT username FROM players WHERE citizen_vote = {max_votes}')
        username_killed = cur.fetchone()[0]
        cur.execute(f"UPDATE players SET dead = 1 WHERE username = '{username_killed}' ")
        con.commit()
    con.close()
    return username_killed

def clear(dead=False):
    con = sqlite3.connect("db.db")
    cur = con.cursor()
    sql = f"UPDATE players SET citizen_vote = 0, mafia_vote = 0, voted = 0"
    if dead:
        sql += ', dead = 0'
    cur.execute(sql)
    con.commit()
    con.close()