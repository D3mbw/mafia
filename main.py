import sqlite3
import threading
from time import sleep
from random import choice
from telebot import TeleBot
import db

TOKEN = '8714079120:AAGazPntabUhjKJ31TL7pjg_WaFvCEPH1Wo'

bot = TeleBot(TOKEN)
game=False
night=True


@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(message.chat.id, 'Привет!')


@bot.message_handler(func=lambda m: m.text.lower() == 'играть')
def send_text(message):
    bot.send_message(message.chat.id, f'{message.from_user.first_name} играет')
    try:
        bot.send_message(message.from_user.id, 'Вы добавлены в игру')
    except Exception:
        pass
    db.insert_player(message.from_user.id, username=message.from_user.username)


def game_loop(message):
    global night, game
    bot.send_message(
        message.chat.id, "Добро пожаловать в игру! Вам дается 1 минута, чтобы познакомиться"
    )
    sleep(15)
    while True:
        if night:
            bot.send_message(
                message.chat.id, "Город засыпает, просыпается мафия. Наступила ночь"
            )
        else:
            bot.send_message(
                message.chat.id, "Город просыпается. Наступил день"
            )
        winner = check_winner()
        if winner == 'Мафия' or winner == 'Горожане':
            game = False
            bot.send_message(
                message.chat.id, text=f'Игра окончена победили: {winner}'
            )
            return
        db.clear(dead=False)
        night = not night
        alive = db.get_all_allive()
        alive_names = [row[0] for row in alive if row[0]]
        alive_str = '\n'.join(alive_names)
        bot.send_message(message.chat.id, text=f'В игре:\n{alive_str}')
        sleep(20)
        autoplay_mafia(message) if night else autoplay_citizen(message)

def autoplay_citizen(message):
    players_roles = db.get_players_roles()
    for player_id, _ in players_roles:
        alive = db.get_all_allive()
        usernames = [row[0] for row in alive if row[0]]
        name = f'robot{player_id}'
        if player_id < 5 and name in usernames:
            usernames.remove(name)
            if usernames:
                vote_username = choice(usernames)
                db.vote('citizen_vote', vote_username, player_id)
                bot.send_message(
                    message.chat.id, f'{name} проголосовал против {vote_username}'
                )
                sleep(0.5) 

def autoplay_mafia(message):
    players_roles = db.get_players_roles()
    for player_id, role in players_roles:
        alive = db.get_all_allive()
        usernames = [row[0] for row in alive if row[0]]
        name = f'robot{player_id}'
        if player_id < 5 and name in usernames and role == 'mafia':
            usernames.remove(name)
            if usernames:
                vote_username = choice(usernames)
                db.vote('mafia_vote', vote_username, player_id)
                bot.send_message(
                    message.chat.id, f'{name} (мафия) выбрал цель для убийства'
                )
                sleep(0.5)

@bot.message_handler(commands=['game'])
def game_start(message):
    global game
    players = db.players_amount()
    if players >= 1 and not game:
        db.set_roles(players)
        players_roles = db.get_all_allive()
        mafia_usernames = db.get_mafia_usernames()
        for player_id, role in players_roles:
            try:
                bot.send_message(player_id, text=role)
                if role == 'mafia':
                    bot.send_message(
                        player_id,
                        text=f'Все члены мафии:\n{mafia_usernames}'
                    )
            except Exception:
                pass
        game = True
        bot.send_message(message.chat.id, text='Игра началась!')
        threading.Thread(target=game_loop, args=(message,)).start()
        return

    bot.send_message(message.chat.id, text='недостаточно людей!')



@bot.message_handler(commands=["kick"])
def kick(message):
    username = ' '.join(message.text.split(' ')[1:])
    alive = db.get_all_allive()
    usernames = [row[0] for row in alive if row[0]]
    if not night:
        if not username in usernames:
            bot.send_message(message.chat.id, 'Такого имени нет')
            return
        voted = db.vote("citizen_vote", username, message.from_user.id)
        if voted:
            bot.send_message(message.chat.id, 'Ваш голос учитан')
            return
        bot.send_message(message.chat.id, 'У вас больше нет права голосовать')
        return 
    bot.send_message(
        message.chat.id, 'Сейчас ночь вы не можете никого выгнать')


@bot.message_handler(commands=["kill"])
def kill(message):
    username = ' '.join(message.text.split(' ')[1:])
    alive = db.get_all_allive()
    usernames = [row[0] for row in alive if row[0]]
    mafia_usernames = db.get_mafia_usernames()
    if night and message.from_user.first_name in mafia_usernames:
        if not username in usernames:
            bot.send_message(message.chat.id, 'Такого имени нет')
            return
        voted = db.vote("mafia_vote", username, message.from_user.id)
        if voted:
            bot.send_message(message.chat.id, 'Ваш голос учитан')
            return
        bot.send_message(message.chat.id, 'У вас больше нет права голосовать')
        return
    bot.send_message(
        message.chat.id, 'Сейчас день вы не можете голосовать')


def get_killed(night):
    if not night:
        username_killed = db.citizens_kill()
        return f'Горожане выгнали: {username_killed}'
    username_killed = db.mafia_kill()
    return f'Мафия убила: {username_killed}'

def check_winner():
    con = sqlite3.connect("db.db")
    cur = con.cursor()
    
    cur.execute('''SELECT COUNT(*) FROM players
                   WHERE role = 'mafia' 
                   AND dead = 0''')
    mafia_allive = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM players WHERE role != 'mafia' AND dead = 0")
    citizen_allive = cur.fetchone()[0]
    
    con.close()
    
    if mafia_allive == 0:
        return 'Горожане'
    if mafia_allive >= citizen_allive:
        return 'Мафия'
    return None

if __name__ == '__main__':
    bot.polling(none_stop=True)