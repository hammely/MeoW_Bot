# update_voice_minutes.py
import aiosqlite
import asyncio

async def update_voice_minutes():
    db_path = 'database/users.db'
    
    # Словарь с данными: {user_id: minutes}
    user_minutes = {
        529392713578315796: 14111,
        634410773707358218: 10618,
        371284411750285314: 10550,
        1191058279649005579: 7499,
        534333662788059138: 7584,
        370977100104073217: 2078,
        994991554232066068: 1862,
        1161010657550938212: 510,
        688369162086514689: 393,
        386186970516422656: 821
    }
    
    print("🔍 Подключаюсь к базе данных...")
    print("=" * 50)
    
    async with aiosqlite.connect(db_path) as db:
        # Показываем текущие значения перед обновлением
        print("\n📊 ТЕКУЩИЕ ЗНАЧЕНИЯ В БД:")
        print("-" * 60)
        for user_id in user_minutes.keys():
            async with db.execute(
                "SELECT id, voice_minutes, messages_count, total_score FROM users WHERE id = ?", 
                (user_id,)
            ) as cursor:
                user = await cursor.fetchone()
                if user:
                    print(f"ID: {user[0]} | Голос: {user[1]} мин | Сообщ: {user[2]} | Очки: {user[3]}")
        
        print("\n" + "=" * 50)
        print("🔄 ОБНОВЛЕНИЕ ГОЛОСОВЫХ МИНУТ:")
        print("-" * 60)
        
        updated_count = 0
        for user_id, minutes in user_minutes.items():
            # Проверяем, существует ли пользователь
            async with db.execute("SELECT id FROM users WHERE id = ?", (user_id,)) as cursor:
                exists = await cursor.fetchone()
            
            if exists:
                # Обновляем voice_minutes
                await db.execute(
                    "UPDATE users SET voice_minutes = ? WHERE id = ?",
                    (minutes, user_id)
                )
                
                # Пересчитываем total_score = voice_minutes + messages_count
                await db.execute('''
                    UPDATE users 
                    SET total_score = voice_minutes + messages_count 
                    WHERE id = ?
                ''', (user_id,))
                
                print(f"✅ {user_id}: voice_minutes = {minutes}")
                updated_count += 1
            else:
                print(f"⚠️ Пользователь {user_id} не найден в БД")
        
        await db.commit()
        
        print("-" * 60)
        print(f"✅ Обновлено {updated_count} пользователей")
        
        # Показываем обновленные значения
        print("\n📊 ОБНОВЛЕННЫЕ ЗНАЧЕНИЯ:")
        print("-" * 60)
        for user_id in user_minutes.keys():
            async with db.execute(
                "SELECT id, voice_minutes, messages_count, total_score FROM users WHERE id = ?", 
                (user_id,)
            ) as cursor:
                user = await cursor.fetchone()
                if user:
                    print(f"ID: {user[0]} | Голос: {user[1]} мин | Сообщ: {user[2]} | Очки: {user[3]}")
        
        print("=" * 50)

if __name__ == "__main__":
    asyncio.run(update_voice_minutes())