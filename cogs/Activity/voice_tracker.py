# cogs/Activity/voice_tracker.py
import disnake
from disnake.ext import commands, tasks
from datetime import datetime
from collections import defaultdict


class VoiceTracker(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

        self.voice_active_users = {}
        self.voice_minutes = defaultdict(int)

        self.VOICE_COINS_PER_MINUTE = 1

        self.voice_minute_tracker.start()
        self.voice_cleanup_task.start()

    async def cog_load(self):
        await self.load_active_users()

    async def load_active_users(self):
        """Загружает активные голосовые сессии из БД при запуске"""
        print("🔄 Загрузка активных голосовых сессий...")
        loaded = 0

        try:
            sessions = await self.db.fetchall("SELECT * FROM voice_sessions")
            for session in sessions:
                user_id, channel_id, guild_id, join_time_str, last_minute_str = session

                guild = self.bot.get_guild(guild_id)
                if not guild:
                    continue

                member = guild.get_member(user_id)
                if not member:
                    continue

                voice_state = member.voice
                if not voice_state or not voice_state.channel or voice_state.channel.id != channel_id:
                    await self.db.execute("DELETE FROM voice_sessions WHERE user_id = ?", (user_id,))
                    continue

                join_time = datetime.fromisoformat(join_time_str)
                last_minute = datetime.fromisoformat(last_minute_str) if last_minute_str else join_time

                self.voice_active_users[user_id] = {
                    'channel_id': channel_id,
                    'join_time': join_time,
                    'guild_id': guild_id,
                    'member': member,
                    'last_minute': last_minute
                }

                loaded += 1

        except Exception as e:
            print(f"❌ Ошибка при загрузке голосовых сессий: {e}")

        print(f"✅ Загружено {loaded} активных голосовых сессий из БД")

    async def check_existing_voice_users(self):
        """Проверяет всех пользователей, уже находящихся в голосовых каналах"""
        print("🔍 Проверка уже подключенных пользователей...")
        loaded = 0

        for guild in self.bot.guilds:
            for member in guild.members:
                if member.bot:
                    continue

                voice_state = member.voice
                if voice_state and voice_state.channel:
                    if member.id not in self.voice_active_users:
                        data = {
                            'channel_id': voice_state.channel.id,
                            'join_time': datetime.now(),
                            'guild_id': guild.id,
                            'member': member,
                            'last_minute': datetime.now()
                        }
                        self.voice_active_users[member.id] = data
                        await self.save_voice_session(member.id, data)
                        loaded += 1
                        print(f"  ✅ Загружен {member.display_name} в {voice_state.channel.name}")

        print(f"✅ Загружено {loaded} уже подключенных пользователей")

    async def save_voice_session(self, user_id: int, data: dict):
        try:
            await self.db.execute('''
                INSERT OR REPLACE INTO voice_sessions 
                (user_id, channel_id, guild_id, join_time, last_minute) 
                VALUES (?, ?, ?, ?, ?)
            ''', (
                user_id,
                data['channel_id'],
                data['guild_id'],
                data['join_time'].isoformat(),
                data['last_minute'].isoformat() if data.get('last_minute') else None
            ))
        except Exception as e:
            print(f"❌ Ошибка при сохранении сессии {user_id}: {e}")

    async def delete_voice_session(self, user_id: int):
        try:
            await self.db.execute("DELETE FROM voice_sessions WHERE user_id = ?", (user_id,))
        except Exception as e:
            print(f"❌ Ошибка при удалении сессии {user_id}: {e}")

    def cog_unload(self):
        if self.voice_minute_tracker.is_running():
            self.voice_minute_tracker.cancel()
        if self.voice_cleanup_task.is_running():
            self.voice_cleanup_task.cancel()

    @tasks.loop(seconds=60)
    async def voice_minute_tracker(self):
        """Каждую минуту начисляем монеты за нахождение в голосовых каналах"""
        current_time = datetime.now()
        users_to_remove = []

        for user_id, data in list(self.voice_active_users.items()):
            member = data.get('member')
            if not member:
                users_to_remove.append(user_id)
                continue

            voice_state = member.voice
            if not voice_state or not voice_state.channel:
                join_time = data['join_time']
                minutes_online = int((current_time - join_time).total_seconds() // 60)

                if minutes_online > 0:
                    await self.award_minutes(member, user_id, minutes_online)

                users_to_remove.append(user_id)
                continue

            last_minute = data.get('last_minute')
            if last_minute and (current_time - last_minute).total_seconds() < 60:
                continue

            await self.award_minutes(member, user_id, 1)

            data['last_minute'] = current_time
            await self.save_voice_session(user_id, data)

        for user_id in users_to_remove:
            if user_id in self.voice_active_users:
                del self.voice_active_users[user_id]
                await self.delete_voice_session(user_id)

    @tasks.loop(minutes=5)
    async def voice_cleanup_task(self):
        """Периодически проверяет и чистит зависшие сессии"""
        current_time = datetime.now()
        users_to_remove = []

        for user_id, data in list(self.voice_active_users.items()):
            member = data.get('member')
            if not member:
                users_to_remove.append(user_id)
                continue

            voice_state = member.voice
            if not voice_state or not voice_state.channel:
                join_time = data['join_time']
                minutes_online = int((current_time - join_time).total_seconds() // 60)

                if minutes_online > 0:
                    await self.award_minutes(member, user_id, minutes_online)

                users_to_remove.append(user_id)
                print(f"🧹 Очистка: пользователь {member.display_name} не в голосовом канале, начислено {minutes_online} минут")

        for user_id in users_to_remove:
            if user_id in self.voice_active_users:
                del self.voice_active_users[user_id]
                await self.delete_voice_session(user_id)

    async def award_minutes(self, member: disnake.Member, user_id: int, minutes: int):
        """Начисляет монеты за указанное количество минут"""
        try:
            await self.db.add_user(member)
            await self.db.update_money(member, minutes * self.VOICE_COINS_PER_MINUTE)

            user_data = await self.db.get_user(member)
            old_score = user_data[6] if user_data and len(user_data) > 6 else 0

            await self.db.update_activity(user_id, voice=minutes)

            if user_data and user_data[8]:
                marriage = await self.db.get_marriage(user_id)
                if marriage:
                    await self.db.update_marriage_time(marriage[0], minutes)

            user_data_new = await self.db.get_user(member)
            new_score = user_data_new[6] if user_data_new else old_score + minutes

            level_up = await self.db.check_level_up(user_id, old_score, new_score)
            if level_up:
                total_reward = sum(level[2] for level in level_up)
                if total_reward > 0:
                    await self.db.update_money(member, total_reward)

                highest = level_up[-1]
                level_num = highest[0]
                role_id = highest[3] if len(highest) > 3 else 0

                all_level_roles = await self.db.get_levels_with_roles()
                for level, rid in all_level_roles:
                    if rid and rid != 0:
                        role = member.guild.get_role(rid)
                        if role and role in member.roles:
                            await member.remove_roles(role, reason="Обновление уровней")

                if role_id and role_id != 0:
                    role = member.guild.get_role(role_id)
                    if role and role not in member.roles:
                        await member.add_roles(role, reason=f"Достигнут уровень {level_num}")
                        try:
                            embed = disnake.Embed(
                                color=0xFF0084,
                                title="🎉 Повышение уровня!",
                                description=f"Поздравляем! Вы достигли **{level_num} уровня**!\n"
                                            f"Вам выдана роль {role.mention} и **{total_reward}** монет!"
                            )
                            await member.send(embed=embed)
                        except:
                            pass

            self.voice_minutes[user_id] += minutes

        except Exception as e:
            print(f"❌ Ошибка при начислении минут {user_id}: {e}")

    @voice_minute_tracker.before_loop
    async def before_tracker(self):
        await self.bot.wait_until_ready()
        print("🔄 Голосовой трекер запущен")

    @voice_cleanup_task.before_loop
    async def before_cleanup(self):
        await self.bot.wait_until_ready()

    @commands.Cog.listener()
    async def on_ready(self):
        """После подключения проверяем, кто уже в голосовых каналах"""
        await self.check_existing_voice_users()

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        """Отслеживаем все изменения в голосовых каналах"""
        if member.bot:
            return

        if before.channel is None and after.channel is not None:
            data = {
                'channel_id': after.channel.id,
                'join_time': datetime.now(),
                'guild_id': member.guild.id,
                'member': member,
                'last_minute': datetime.now()
            }
            self.voice_active_users[member.id] = data
            await self.save_voice_session(member.id, data)
            print(f"🔊 {member.display_name} зашел в {after.channel.name}")

        elif before.channel is not None and after.channel is None:
            if member.id in self.voice_active_users:
                data = self.voice_active_users[member.id]
                join_time = data['join_time']
                current_time = datetime.now()
                minutes_online = int((current_time - join_time).total_seconds() // 60)

                if minutes_online > 0:
                    await self.award_minutes(member, member.id, minutes_online)

                del self.voice_active_users[member.id]
                await self.delete_voice_session(member.id)
                print(f"🔇 {member.display_name} вышел из {before.channel.name}, пробыл {minutes_online} минут")

        elif before.channel is not None and after.channel is not None and before.channel != after.channel:
            if member.id in self.voice_active_users:
                self.voice_active_users[member.id]['channel_id'] = after.channel.id
                await self.save_voice_session(member.id, self.voice_active_users[member.id])
                print(f"🔄 {member.display_name} перешел из {before.channel.name} в {after.channel.name}")
            else:
                data = {
                    'channel_id': after.channel.id,
                    'join_time': datetime.now(),
                    'guild_id': member.guild.id,
                    'member': member,
                    'last_minute': datetime.now()
                }
                self.voice_active_users[member.id] = data
                await self.save_voice_session(member.id, data)
                print(f"➕ {member.display_name} обнаружен при переходе, добавлен в трекер")

    @commands.command(name="голос")
    async def voice_stats(self, ctx):
        """Показывает статистику голосовой активности"""
        embed = disnake.Embed(
            title="🔊 Статистика голосовых каналов",
            color=0xFF0084
        )

        active_count = len(self.voice_active_users)
        total_minutes = sum(self.voice_minutes.values())

        embed.add_field(name="Сейчас в голосе", value=f"{active_count} пользователей")
        embed.add_field(name="Всего минут за сессию", value=f"{total_minutes}")

        if active_count > 0:
            active_users = ""
            for user_id, data in list(self.voice_active_users.items())[:10]:
                member = data.get('member')
                if member:
                    join_time = data['join_time']
                    minutes = int((datetime.now() - join_time).total_seconds() // 60)
                    active_users += f"• {member.display_name}: {minutes} мин\n"

            embed.add_field(name="Активные пользователи", value=active_users or "Нет данных", inline=False)

        await ctx.send(embed=embed)

    @commands.command(name="тест_голос")
    @commands.has_permissions(administrator=True)
    async def test_voice(self, ctx):
        """Тестирует работу голосового трекера"""
        embed = disnake.Embed(
            title="🔊 Диагностика голосового трекера",
            color=0xFF0084
        )

        try:
            table_exists = await self.db.fetchone(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='voice_sessions'"
            )
            embed.add_field(name="Таблица voice_sessions", value="✅ Есть" if table_exists else "❌ Нет")

            if table_exists:
                count = await self.db.fetchone("SELECT COUNT(*) FROM voice_sessions")
                session_count = count[0] if count else 0
                embed.add_field(name="Сохраненных сессий", value=session_count)
        except Exception as e:
            embed.add_field(name="Таблица voice_sessions", value=f"❌ Ошибка: {e}")

        embed.add_field(name="Активных в памяти", value=len(self.voice_active_users))

        members_in_voice = []
        for member in ctx.guild.members:
            if member.voice and member.voice.channel and not member.bot:
                members_in_voice.append(f"• {member.display_name} в {member.voice.channel.name}")

        embed.add_field(
            name="Реально в голосе",
            value="\n".join(members_in_voice) if members_in_voice else "Никого нет",
            inline=False
        )

        await ctx.send(embed=embed)


def setup(bot):
    bot.add_cog(VoiceTracker(bot))