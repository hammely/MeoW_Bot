# edit_db.py
import aiosqlite
import asyncio

async def edit_user():
    db_path = 'database/users.db'
    
    async with aiosqlite.connect(db_path) as db:
        print("\n📊 РЕДАКТОР БАЗЫ ДАННЫХ")
        print("=" * 50)
        
        # Показываем пользователей с voice_minutes
        async with db.execute("SELECT id, money, reputation, voice_minutes, messages_count, total_score FROM users") as cursor:
            users = await cursor.fetchall()
            print("\nТекущие пользователи:")
            print("-" * 80)
            for user in users:
                print(f"  ID: {user[0]} | Деньги: {user[1]} | Репутация: {user[2]} | Голос: {user[3]} мин | Сообщ: {user[4]} | Очки: {user[5]}")
            print("-" * 80)
        
        print("\n" + "=" * 50)
        user_id = int(input("Введите ID пользователя для редактирования: "))
        
        # Получаем данные пользователя
        async with db.execute("SELECT * FROM users WHERE id = ?", (user_id,)) as cursor:
            user = await cursor.fetchone()
            
        if not user:
            print("❌ Пользователь не найден!")
            return
        
        print(f"\n📝 Редактирование пользователя {user_id}:")
        print(f"  1. Деньги: {user[1]}")
        print(f"  2. Репутация: {user[2]}")
        print(f"  3. Голосовые минуты: {user[3]}")
        print(f"  4. Количество сообщений: {user[4]}")
        print(f"  5. Очки (total_score): {user[6]}")
        print(f"  6. Статус: {user[9]}")
        
        choice = input("\nЧто изменить? (1-6): ")
        
        if choice == "1":
            new_value = int(input("Новая сумма денег: "))
            await db.execute("UPDATE users SET money = ? WHERE id = ?", (new_value, user_id))
            print("✅ Деньги обновлены!")
            
        elif choice == "2":
            new_value = int(input("Новое значение репутации: "))
            await db.execute("UPDATE users SET reputation = ? WHERE id = ?", (new_value, user_id))
            print("✅ Репутация обновлена!")
            
        elif choice == "3":
            new_value = int(input("Новое количество голосовых минут: "))
            await db.execute("UPDATE users SET voice_minutes = ? WHERE id = ?", (new_value, user_id))
            print("✅ Голосовые минуты обновлены!")
            
        elif choice == "4":
            new_value = int(input("Новое количество сообщений: "))
            await db.execute("UPDATE users SET messages_count = ? WHERE id = ?", (new_value, user_id))
            print("✅ Количество сообщений обновлено!")
            
        elif choice == "5":
            new_value = int(input("Новое количество очков: "))
            await db.execute("UPDATE users SET total_score = ? WHERE id = ?", (new_value, user_id))
            print("✅ Очки обновлены!")
            
        elif choice == "6":
            new_value = input("Новый статус: ")
            await db.execute("UPDATE users SET status = ? WHERE id = ?", (new_value, user_id))
            print("✅ Статус обновлен!")
        
        # Автоматически пересчитываем total_score если нужно
        if choice in ["3", "4"]:
            await db.execute('''
                UPDATE users 
                SET total_score = voice_minutes + messages_count 
                WHERE id = ?
            ''', (user_id,))
            print("🔄 total_score автоматически пересчитан!")
        
        await db.commit()
        
        # Показываем обновленные данные
        async with db.execute("SELECT id, money, reputation, voice_minutes, messages_count, total_score FROM users WHERE id = ?", (user_id,)) as cursor:
            updated = await cursor.fetchone()
            print(f"\n✅ Обновленные данные:")
            print(f"   Деньги: {updated[1]} | Репутация: {updated[2]} | Голос: {updated[3]} мин | Сообщ: {updated[4]} | Очки: {updated[5]}")

asyncio.run(edit_user())