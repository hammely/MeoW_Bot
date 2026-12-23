# cogs/Profile/profile_core.py
import disnake
from disnake.ext import commands


class ProfileCore(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    def get_activity_cog(self):
        return self.bot.get_cog('VoiceTracker')

    async def get_partner_info(self, user_id):
        try:
            marriage_data = await self.db.get_marriage_profile(user_id)
            if marriage_data:
                if marriage_data['user1_id'] == user_id:
                    partner_id = marriage_data['user2_id']
                else:
                    partner_id = marriage_data['user1_id']

                partner = await self.bot.fetch_user(partner_id)
                return {
                    'partner': partner,
                    'marriage_data': marriage_data
                }
        except Exception as e:
            print(f"Ошибка при получении информации о паре: {e}")
        return None

    async def get_user_stats(self, user_id):
        user_data = await self.db.get_user_by_id(user_id)
        if not user_data:
            return None

        stats = {
            'money': user_data[1],
            'reputation': user_data[2],
            'voice_minutes': user_data[3],
            'messages': user_data[4],
            'total_score': user_data[6],
            'joined_date': user_data[7],
            'partner_id': user_data[8]
        }

        activity_cog = self.get_activity_cog()
        if activity_cog:
            stats['current_voice'] = activity_cog.voice_minutes.get(user_id, 0)
            stats['current_messages'] = activity_cog.message_counts.get(user_id, 0)

        return stats

    async def get_user_positions(self, user_id):
        return {
            'money': await self.db.get_user_position(user_id, 'money'),
            'reputation': await self.db.get_user_position(user_id, 'reputation'),
            'voice': await self.db.get_user_position(user_id, 'voice'),
            'messages': await self.db.get_user_position(user_id, 'messages'),
            'total_score': await self.db.get_user_position(user_id, 'total_score')
        }


def setup(bot):
    bot.add_cog(ProfileCore(bot))