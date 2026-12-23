# utils/db/edit_users.py
import aiosqlite
import asyncio

async def edit_user_data():
    """Редактирует данные пользователя в таблице users"""
    db_path = 'database/users.db'
    
    print(f"🔍 Подключаюсь к базе данных {db_path}...")
    print("=" * 50)
    
    async with aiosqlite.connect(db_path) as conn:
        # Показываем всех пользователей
        cursor = await conn.execute("SELECT id, money, reputation, voice_minutes, messages_count, total_score FROM users")
        users = await cursor.fetchall()
        
        if not users:
            print("📭 Таблица users пуста")
            return
        
        print("\n📋 Список пользователей:")
        print("-" * 80)
        for user in users:
            print(f"ID: {user[0]} | Монет: {user[1]} | Реп: {user[2]} | Голос: {user[3]}мин | Сообщ: {user[4]} | Очки: {user[5]}")
        print("-" * 80)
        
        while True:
            print("\n🛠️  Редактирование таблицы users")
            print("1. Изменить баланс пользователя")
            print("2. Изменить репутацию")
            print("3. Изменить голосовые минуты")
            print("4. Изменить количество сообщений")
            print("5. Изменить total_score")
            print("6. Добавить нового пользователя вручную")
            print("7. Показать всех пользователей")
            print("0. Выход")
            
            choice = input("\nВыберите действие: ").strip()
            
            if choice == "0":
                break
            
            elif choice == "1":
                user_id = input("ID пользователя: ").strip()
                amount = int(input("Сумма (может быть отрицательной): ").strip())
                
                await conn.execute(
                    "UPDATE users SET money = money + ? WHERE id = ?",
                    (amount, user_id)
                )
                await conn.commit()
                print(f"✅ Баланс пользователя {user_id} изменен на {amount}")
            
            elif choice == "2":
                user_id = input("ID пользователя: ").strip()
                amount = int(input("Изменение репутации: ").strip())
                
                await conn.execute(
                    "UPDATE users SET reputation = reputation + ? WHERE id = ?",
                    (amount, user_id)
                )
                await conn.commit()
                print(f"✅ Репутация пользователя {user_id} изменена на {amount}")
            
            elif choice == "3":
                user_id = input("ID пользователя: ").strip()
                minutes = int(input("Добавить минут: ").strip())
                
                await conn.execute(
                    "UPDATE users SET voice_minutes = voice_minutes + ? WHERE id = ?",
                    (minutes, user_id)
                )
                await conn.commit()
                print(f"✅ Голосовые минуты пользователя {user_id} увеличены на {minutes}")
            
            elif choice == "4":
                user_id = input("ID пользователя: ").strip()
                messages = int(input("Добавить сообщений: ").strip())
                
                await conn.execute(
                    "UPDATE users SET messages_count = messages_count + ? WHERE id = ?",
                    (messages, user_id)
                )
                await conn.commit()
                print(f"✅ Сообщения пользователя {user_id} увеличены на {messages}")
            
            elif choice == "5":
                user_id = input("ID пользователя: ").strip()
                score = int(input("Установить total_score: ").strip())
                
                await conn.execute(
                    "UPDATE users SET total_score = ? WHERE id = ?",
                    (score, user_id)
                )
                await conn.commit()
                print(f"✅ Total_score пользователя {user_id} установлен на {score}")
            
            elif choice == "6":
                user_id = input("ID пользователя: ").strip()
                money = int(input("Начальный баланс: ").strip())
                
                # Проверяем, есть ли уже такой пользователь
                cursor = await conn.execute("SELECT id FROM users WHERE id = ?", (user_id,))
                exists = await cursor.fetchone()
                
                if exists:
                    print(f"❌ Пользователь с ID {user_id} уже существует!")
                else:
                    from datetime import datetime
                    joined_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    
                    await conn.execute('''
                        INSERT INTO users 
                        (id, money, reputation, voice_minutes, messages_count, total_score, joined_date) 
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (user_id, money, 0, 0, 0, 0, joined_date))
                    await conn.commit()
                    print(f"✅ Пользователь {user_id} добавлен с балансом {money}")
            
            elif choice == "7":
                cursor = await conn.execute("SELECT id, money, reputation, voice_minutes, messages_count, total_score FROM users")
                users = await cursor.fetchall()
                print("\n📋 Список пользователей:")
                print("-" * 80)
                for user in users:
                    print(f"ID: {user[0]} | Монет: {user[1]} | Реп: {user[2]} | Голос: {user[3]}мин | Сообщ: {user[4]} | Очки: {user[5]}")
                print("-" * 80)

if __name__ == "__main__":
    asyncio.run(edit_user_data())
    input("\nНажмите Enter для выхода...")