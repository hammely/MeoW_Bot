# cogs/Profile/profile_image.py
import disnake
from disnake.ext import commands, tasks
from datetime import datetime
import os
from PIL import Image, ImageDraw
import aiohttp
import io
import hashlib
import json
import time
from utils.image_base import ImageBase


class ProfileImage(commands.Cog, ImageBase):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        self.profile_core = bot.get_cog('ProfileCore')

        self.ensure_cache_dirs()

        self.profile_template = 'assets/images/profile.png'
        self.font_roboto = 'assets/fonts/Roboto.ttf'

        self.TARGET_SIZE = (1200, 600)
        self.AVATAR_SIZE = 270
        self.PARTNER_AVATAR_SIZE = 140

        self.figma_coords = {
            'avatar': (90, 46),
            'progress': (393, 310, 573, 10),
            'nick': (400, 48),
            'voice': (477, 204),
            'messages': (726, 204),
            'balance': (976, 204),
            'reputation': (220, 356),
            'score': (399, 480),
            'top': (399, 440),
            'level': (1020, 296),
            'partner_avatar': (937, 384),
            'partner_name': (649, 480),
            'status': (400, 125)
        }

        self.avatar_memory_cache = {}
        self.MAX_MEMORY_CACHE = 20

        self._preload_fonts()
        self.clean_cache_task.start()

    def _preload_fonts(self):
        sizes = [20, 32, 40]
        for size in sizes:
            self.get_font(self.font_roboto, size)
        print(f"✅ Предзагружено {len(sizes)} размеров шрифтов")

    @tasks.loop(hours=24)
    async def clean_cache_task(self):
        self.clean_old_cache(max_age_hours=24, max_size_mb=500)

    @clean_cache_task.before_loop
    async def before_clean_cache(self):
        await self.bot.wait_until_ready()

    async def download_avatar(self, url):
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status == 200:
                    return await resp.read()
        return None

    def round_corners(self, im, rad):
        circle = Image.new('L', (rad * 2, rad * 2), 0)
        draw = ImageDraw.Draw(circle)
        draw.ellipse((0, 0, rad * 2, rad * 2), fill=255)
        alpha = Image.new('L', im.size, 255)
        w, h = im.size
        alpha.paste(circle.crop((0, 0, rad, rad)), (0, 0))
        alpha.paste(circle.crop((0, rad, rad, rad * 2)), (0, h - rad))
        alpha.paste(circle.crop((rad, 0, rad * 2, rad)), (w - rad, 0))
        alpha.paste(circle.crop((rad, rad, rad * 2, rad * 2)), (w - rad, h - rad))
        im.putalpha(alpha)
        return im

    async def get_cached_avatar(self, user, size):
        url_hash = hashlib.md5(f"{user.display_avatar.url}_{size}".encode()).hexdigest()

        if url_hash in self.avatar_memory_cache:
            return self.avatar_memory_cache[url_hash]

        disk_cache_path = f"cache/avatars/{url_hash}.png"
        if os.path.exists(disk_cache_path):
            avatar = Image.open(disk_cache_path).convert('RGBA')
            self._add_to_memory_cache(url_hash, avatar)
            return avatar

        avatar_data = await self.download_avatar(user.display_avatar.url)
        if not avatar_data:
            return None

        avatar = Image.open(io.BytesIO(avatar_data)).convert('RGBA')
        avatar = avatar.resize((size, size))
        avatar = self.round_corners(avatar, 10)

        avatar.save(disk_cache_path, 'PNG', optimize=True)
        self._add_to_memory_cache(url_hash, avatar)

        return avatar

    def _add_to_memory_cache(self, key, image):
        self.avatar_memory_cache[key] = image
        if len(self.avatar_memory_cache) > self.MAX_MEMORY_CACHE:
            removed_key = next(iter(self.avatar_memory_cache))
            del self.avatar_memory_cache[removed_key]

    def draw_progress_bar(self, draw, x, y, width, height, progress, bg_color=(234, 234, 234), fill_color=None):
        x, y, width, height = int(x), int(y), int(width), int(height)
        radius = height // 2
        draw.rounded_rectangle([x, y, x + width, y + height], radius=radius, fill=bg_color, outline=None)
        if progress > 0:
            if fill_color is None:
                fill_color = (255, 0, 132)
            fill_width = int(width * progress)
            if fill_width > 0:
                draw.rounded_rectangle([x, y, x + fill_width, y + height], radius=radius, fill=fill_color, outline=None)

    def get_profile_cache_key(self, user_id, user_data, stats, positions):
        data = {
            'version': '2.2',
            'user_id': user_id,
            'money': user_data[1] if len(user_data) > 1 else 0,
            'reputation': user_data[2] if len(user_data) > 2 else 0,
            'voice': user_data[3] if len(user_data) > 3 else 0,
            'messages': user_data[4] if len(user_data) > 4 else 0,
            'score': user_data[6] if len(user_data) > 6 else 0,
            'status': user_data[9] if len(user_data) > 9 else None,
            'top': stats.get('top_position'),
            'level': stats.get('level_info', {}).get('current_level', 0),
            'money_pos': positions.get('money'),
            'reputation_pos': positions.get('reputation')
        }
        return hashlib.md5(json.dumps(data, sort_keys=True).encode()).hexdigest()

    async def create_profile_image(self, user_data, member, stats, positions):
        start_time = time.time()

        cache_key = self.get_profile_cache_key(member.id, user_data, stats, positions)
        cache_path = f"cache/profiles/{cache_key}.png"

        if os.path.exists(cache_path):
            elapsed = time.time() - start_time
            print(f"📸 Профиль из кэша за {elapsed:.2f}с")
            return cache_path

        print(f"🖼️ Создаю новый профиль для {member.display_name}")

        template = self.get_background(self.profile_template, self.TARGET_SIZE)
        img = template.copy()
        draw = ImageDraw.Draw(img, 'RGBA')

        font_large = self.get_font(self.font_roboto, 40)
        font_medium = self.get_font(self.font_roboto, 32)
        font_small = self.get_font(self.font_roboto, 20)

        avatar = await self.get_cached_avatar(member, self.AVATAR_SIZE)
        if avatar:
            avatar_x, avatar_y = self.figma_coords['avatar']
            img.paste(avatar, (avatar_x, avatar_y), avatar)

        money = user_data[1] if len(user_data) > 1 else 0
        reputation = user_data[2] if len(user_data) > 2 else 0
        voice_minutes = user_data[3] if len(user_data) > 3 else 0
        messages_count = user_data[4] if len(user_data) > 4 else 0
        total_score = user_data[6] if len(user_data) > 6 else 0
        status = user_data[9] if len(user_data) > 9 else None

        partner_info = await self.profile_core.get_partner_info(member.id) if self.profile_core else None

        voice_hours = int(voice_minutes // 60)
        voice_mins = int(voice_minutes % 60)
        voice_str = f"{voice_hours}ч {voice_mins}м" if voice_hours > 0 else f"{voice_mins}м"

        top_position = stats.get('top_position', '—')
        if top_position and top_position != '—':
            top_position = f"#{top_position}"

        level_info = stats.get('level_info', {})
        current_level = level_info.get('current_level', 0)
        next_required = level_info.get('required_for_next', 100)

        if current_level == 0:
            progress_percent = total_score / next_required if next_required > 0 else 0
        else:
            current_level_data = await self.db.get_level_info(current_level)
            current_required = current_level_data[1] if current_level_data else 0
            if next_required > current_required:
                progress_percent = (total_score - current_required) / (next_required - current_required)
            else:
                progress_percent = 1.0

        progress_percent = min(max(progress_percent, 0.0), 1.0)

        level_x, level_y = self.figma_coords['level']
        level_text = f"{current_level} lvl" if current_level > 0 else "0 lvl"
        draw.text((level_x, level_y), level_text, fill=(0, 0, 0), font=font_medium)

        progress_x, progress_y, progress_width, progress_height = self.figma_coords['progress']
        self.draw_progress_bar(draw, progress_x, progress_y, progress_width, progress_height, progress_percent, bg_color=(234, 234, 234))

        nick_x, nick_y = self.figma_coords['nick']
        draw.text((nick_x, nick_y), truncate_text(member.display_name, 20), fill=(0, 0, 0), font=font_large)

        voice_x, voice_y = self.figma_coords['voice']
        draw.text((voice_x, voice_y), voice_str, fill=(0, 0, 0), font=font_medium)

        messages_x, messages_y = self.figma_coords['messages']
        draw.text((messages_x, messages_y), str(messages_count), fill=(0, 0, 0), font=font_medium)

        balance_x, balance_y = self.figma_coords['balance']
        draw.text((balance_x, balance_y), str(money), fill=(0, 0, 0), font=font_medium)

        rep_x, rep_y = self.figma_coords['reputation']
        draw.text((rep_x, rep_y), f"{reputation}", fill=(0, 0, 0), font=font_medium)

        if status:
            status_x, status_y = self.figma_coords['status']
            draw.text((status_x, status_y), truncate_text(status, 40), fill=(0, 0, 0), font=font_small)
        else:
            status_x, status_y = self.figma_coords['status']
            draw.text((status_x, status_y), "Статуса нет", fill=(0, 0, 0), font=font_small)

        score_x, score_y = self.figma_coords['score']
        draw.text((score_x, score_y), f"{str(total_score)} очков", fill=(0, 0, 0), font=font_medium)

        top_x, top_y = self.figma_coords['top']
        draw.text((top_x, top_y), f"{top_position} в топе", fill=(0, 0, 0), font=font_medium)

        if partner_info:
            partner = partner_info['partner']
            partner_avatar = await self.get_cached_avatar(partner, self.PARTNER_AVATAR_SIZE)
            if partner_avatar:
                partner_avatar_x, partner_avatar_y = self.figma_coords['partner_avatar']
                img.paste(partner_avatar, (partner_avatar_x, partner_avatar_y), partner_avatar)
            partner_name_x, partner_name_y = self.figma_coords['partner_name']
            draw.text((partner_name_x, partner_name_y), truncate_text(partner.display_name, 10),
                      fill=(0, 0, 0), font=font_medium)
        else:
            no_partner_x, no_partner_y = self.figma_coords['partner_name']
            draw.text((no_partner_x, no_partner_y), "нет", fill=(0, 0, 0), font=font_medium)

        img.save(cache_path, 'PNG', optimize=True)
        elapsed = time.time() - start_time
        print(f"✨ Новый профиль создан за {elapsed:.2f}с")
        return cache_path

    @commands.slash_command(name='профиль', description='👤 Показать профиль пользователя')
    async def profile(self, interaction, member: disnake.Member = None):
        if not member:
            member = interaction.author

        await interaction.response.defer()

        try:
            await self.db.add_user(member)

            user_data = await self.db.get_user(member)
            if not user_data:
                return await interaction.followup.send("❌ Данные пользователя не найдены", ephemeral=True)

            user_data_list = list(user_data)

            activity_cog = self.bot.get_cog('VoiceTracker')
            if activity_cog:
                current_voice = getattr(activity_cog, 'voice_minutes', {}).get(member.id, 0)
                current_messages = getattr(activity_cog, 'message_counts', {}).get(member.id, 0)

                if len(user_data_list) > 3:
                    user_data_list[3] = max(user_data_list[3], current_voice)
                if len(user_data_list) > 4:
                    user_data_list[4] = max(user_data_list[4], current_messages)

            if len(user_data_list) > 3 and len(user_data_list) > 4:
                user_data_list[6] = user_data_list[3] + user_data_list[4]

            user_data = tuple(user_data_list)
            total_score = user_data[6]

            try:
                level_info = await self.db.get_user_level(total_score)
            except Exception as e:
                print(f"Ошибка при получении уровня: {e}")
                level_info = {'current_level': 0, 'required_for_next': 100, 'role_name': "Новичок"}

            top_position = await self.db.get_user_position(member.id, 'total_score')

            positions = {
                'money': await self.db.get_user_position(member.id, 'money'),
                'reputation': await self.db.get_user_position(member.id, 'reputation'),
                'voice': await self.db.get_user_position(member.id, 'voice'),
                'messages': await self.db.get_user_position(member.id, 'messages')
            }

            stats = {
                'top_position': top_position or '—',
                'level_info': level_info
            }

            image_path = await self.create_profile_image(user_data, member, stats, positions)

            file = disnake.File(image_path, filename=f'profile_{member.id}.png')
            await interaction.followup.send(file=file)

        except FileNotFoundError as e:
            print(f"Ошибка: {e}")
            await interaction.followup.send("❌ Шаблон профиля не найден", ephemeral=True)
        except Exception as e:
            print(f"Ошибка при создании профиля: {e}")
            await interaction.followup.send("❌ Произошла ошибка", ephemeral=True)


def truncate_text(text, max_length=20):
    if len(text) > max_length:
        return text[:max_length - 3] + "..."
    return text


def setup(bot):
    bot.add_cog(ProfileImage(bot))