# utils/db/fix_abusers.py
import aiosqlite
import asyncio
from datetime import datetime
import disnake
from disnake.ext import commands

# Настройки
DB_PATH = 'database/users.db'
FAIR_MAX_BALANCE = 100000  # Честный максимум 100 000 монет

# Список ID каналов для отправки сообщения (замени на свои)
LOG_CHANNEL_ID = 1468367307746181231  # канал аудит-сообщений
ANNOUNCE_CHANNEL_ID = 1279837564475281599  # канал для объявлений (например, #общее)

# ID пользователей, которые злоупотребляли (можно оставить пустым для автоопределения)
SUSPICIOUS_USERS = [
    634410773707358218,   # 30 млн
    1191058279649005579,  # 1.1 млн
    529392713578315796,   # 1 млн
    371284411750285314,   # 1 млн
]

# Эмодзи для сообщения
WARN_EMOJI = "<:warn_meow:1483029877262258268>"
COIN_EMOJI = "<:coin_meow:1483235621781635094>"
CHECK_EMOJI = "<:check_meow:1483250735058780251>"
STAR_EMOJI = "<:star1_meow:1483237646938542163>"


async def get_suspicious_users(conn):
    """Находит пользователей с балансом выше честного максимума"""
    cursor = await conn.execute(
        "SELECT id, money FROM users WHERE money > ? ORDER BY money DESC",
        (FAIR_MAX_BALANCE,)
    )
    return await cursor.fetchall()


async def get_user_transactions(conn, user_id, limit=10):
    """Получает последние транзакции пользователя"""
    cursor = await conn.execute('''
        SELECT amount, description, time FROM transactions 
        WHERE user_id = ? 
        ORDER BY time DESC 
        LIMIT ?
    ''', (user_id, limit))
    return await cursor.fetchall()


async def get_user_games_count(conn, user_id):
    """Получает количество сыгранных игр за день"""
    cursor = await conn.execute(
        "SELECT daily_games FROM users WHERE id = ?",
        (user_id,)
    )
    result = await cursor.fetchone()
    return result[0] if result else 0


async def fix_abusers():
    """Основная функция"""
    print("🔍 Анализ балансов пользователей...")
    print("=" * 50)
    
    async with aiosqlite.connect(DB_PATH) as conn:
        # Находим нарушителей
        abusers = await get_suspicious_users(conn)
        
        if not abusers:
            print("✅ Нарушителей не найдено. Все балансы в норме.")
            return None, []
        
        print(f"\n🚨 Найдено {len(abusers)} пользователей с балансом выше {FAIR_MAX_BALANCE}:")
        for user_id, balance in abusers:
            print(f"  • {user_id}: {balance} {COIN_EMOJI}")
        
        print("\n" + "=" * 50)
        print("📊 Анализ транзакций нарушителей...")
        
        abusers_data = []
        for user_id, old_balance in abusers:
            # Получаем транзакции
            transactions = await get_user_transactions(conn, user_id, 5)
            games_count = await get_user_games_count(conn, user_id)
            
            abusers_data.append({
                'user_id': user_id,
                'old_balance': old_balance,
                'new_balance': FAIR_MAX_BALANCE,
                'transactions': transactions,
                'games_count': games_count
            })
            
            print(f"\n  👤 Пользователь {user_id}:")
            print(f"     Баланс: {old_balance} → {FAIR_MAX_BALANCE} (-{old_balance - FAIR_MAX_BALANCE})")
            print(f"     Сыграно игр сегодня: {games_count}")
            print(f"     Последние транзакции:")
            for amount, desc, time in transactions[:3]:
                emoji = "➕" if amount > 0 else "➖"
                print(f"       {emoji} {abs(amount)} — {desc[:50]}")
        
        print("\n" + "=" * 50)
        print("⚠️  ВНИМАНИЕ! Будет произведена корректировка балансов!")
        print(f"   Новый максимум: {FAIR_MAX_BALANCE} {COIN_EMOJI}")
        print("   Нарушители получат предупреждение в историю наказаний.")
        
        # Подтверждение
        confirm = input("\nПродолжить? (y/n): ").strip().lower()
        if confirm != 'y':
            print("❌ Операция отменена.")
            return None, []
        
        # Корректируем балансы
        print("\n🔄 Корректировка балансов...")
        for data in abusers_data:
            user_id = data['user_id']
            new_balance = data['new_balance']
            
            await conn.execute(
                "UPDATE users SET money = ? WHERE id = ?",
                (new_balance, user_id)
            )
            
            # Добавляем запись в историю наказаний
            now = int(datetime.now().timestamp())
            await conn.execute('''
                INSERT INTO punishments (user_id, moderator_id, type, reason, time)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, 0, 'balance_reset', f'Превышение честного лимита ({data["old_balance"]} → {new_balance})', now))
            
            print(f"  ✅ {user_id}: {data['old_balance']} → {new_balance}")
        
        await conn.commit()
        
        print("\n✅ Корректировка завершена!")
        
        return abusers_data, abusers


def create_announcement_embed(abusers_data):
    """Создаёт эмбед для объявления в чате"""
    
    # Формируем список нарушителей
    offenders_list = []
    for data in abusers_data:
        user_id = data['user_id']
        old_balance = data['old_balance']
        new_balance = data['new_balance']
        lost = old_balance - new_balance
        offenders_list.append(f"<@{user_id}>")
    
    # Список транзакций для примера
    sample_transactions = []
    for data in abusers_data[:2]:  # Показываем первые 2 для примера
        for amount, desc, _ in data['transactions'][:2]:
            if amount > 0:
                sample_transactions.append(f"  • +{amount} — {desc[:40]}")
    
    embed = disnake.Embed(
        title=f"{WARN_EMOJI} Обнаружено нарушение правил экономики!",
        description=(
            "**Система безопасности бота выявила злоупотребление азартными играми.**\n\n"
            "Некоторые пользователи использовали уязвимости в слотах и монетке для "
            "нечестного заработка, создавая дисбаланс в экономике сервера.\n\n"
            "**В результате:**\n"
            f"• Балансы нарушителей скорректированы до честного максимума **{FAIR_MAX_BALANCE}** {COIN_EMOJI}\n"
            f"• В историю наказаний добавлены записи\n"
            f"• Введены строгие лимиты на азартные игры\n\n"
            f"**Нарушители:**\n"
            f"{', '.join(offenders_list)}\n\n"
            "**Напоминание о новых правилах:**\n"
            f"{STAR_EMOJI} Максимальная ставка: **{50000}** {COIN_EMOJI}\n"
            f"{STAR_EMOJI} Кулдаун между играми: **10 секунд**\n"
            f"{STAR_EMOJI} Дневной лимит: **100 игр**\n\n"
            "**Играйте честно и удачи!** 🎲"
        ),
        color=0x555D62
    )
    
    # Добавляем пример транзакций, если есть
    if sample_transactions:
        embed.add_field(
            name="📋 Пример подозрительных транзакций",
            value="\n".join(sample_transactions[:4]),
            inline=False
        )
    
    embed.set_footer(text="Нарушения зафиксированы автоматически")
    embed.timestamp = datetime.now()
    
    return embed


async def send_announcement(bot, abusers_data):
    """Отправляет объявление в чат"""
    if not abusers_data:
        return
    
    embed = create_announcement_embed(abusers_data)
    
    # Отправляем в канал аудита
    log_channel = bot.get_channel(LOG_CHANNEL_ID)
    if log_channel:
        await log_channel.send(embed=embed)
        print(f"📝 Отправлено в канал аудита")
    
    # Отправляем в общий канал (публичное объявление)
    announce_channel = bot.get_channel(ANNOUNCE_CHANNEL_ID)
    if announce_channel:
        await announce_channel.send(embed=embed)
        print(f"📢 Отправлено в канал объявлений")


async def main():
    """Запуск скрипта"""
    print("=" * 50)
    print("🛡️  СКРИПТ КОРРЕКЦИИ БАЛАНСОВ НАРУШИТЕЛЕЙ")
    print("=" * 50)
    
    abusers_data, abusers = await fix_abusers()
    
    if abusers_data:
        print("\n" + "=" * 50)
        print("📢 Для отправки объявления в Discord:")
        print("   Запустите бота и вызовите команду:")
        print("   !отправить_отчет")
        print("=" * 50)
    
    return abusers_data


if __name__ == "__main__":
    asyncio.run(main())
    input("\nНажмите Enter для выхода...")