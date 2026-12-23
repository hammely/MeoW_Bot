# cogs/Marriage/marriage_profile.py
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


class MarriageProfileImage(commands.Cog, ImageBase):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

        self.ensure_cache_dirs()
        os.makedirs('temp', exist_ok=True)

        self.marriage_template = 'assets/images/marriage_profile.png'
        self.font_roboto = 'assets/fonts/Roboto.ttf'

        self.TARGET_SIZE = (1200, 600)
        self.AVATAR_SIZE = 230

        self.figma_coords = {
            'avatar1': (234, 126),
            'avatar2': (735, 126),
            'name1': (347, 405),
            'name2': (845, 405),
            'balance': (615, 495),
            'time': (380, 495),
            'days': (875, 495),
            'payment': (595, 400),
        }

        self.avatar_memory_cache = {}
        self.MAX_MEMORY_CACHE = 20
        self.marriage_cog = None

        self._preload_fonts()
        self.clean_cache_task.start()

    def _preload_fonts(self):
        sizes = [15, 24, 32]
        for size in sizes:
            self.get_font(self.font_roboto, size)
        print(f"✅ Предзагружено {len(sizes)} размеров шрифтов для профиля брака")

    @tasks.loop(hours=24)
    async def clean_cache_task(self):
        self.clean_old_cache(max_age_hours=24, max_size_mb=500)

    @clean_cache_task.before_loop
    async def before_clean_cache(self):
        await self.bot.wait_until_ready()

    def get_marriage_cog(self):
        if not self.marriage_cog:
            self.marriage_cog = self.bot.get_cog('Marriage')
        return self.marriage_cog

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

    async def get_cached_avatar(self, user, size=395):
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

    def get_marriage_cache_key(self, marriage_data, user1, user2):
        data = {
            'version': '1.0',
            'marriage_id': marriage_data['marriage_id'],
            'balance': marriage_data['balance'],
            'total_minutes': marriage_data['total_minutes'],
            'days_married': (datetime.now() - datetime.strptime(marriage_data['created_at'], '%Y-%m-%d %H:%M:%S')).days,
            'user1_id': user1.id,
            'user2_id': user2.id,
        }
        return hashlib.md5(json.dumps(data, sort_keys=True).encode()).hexdigest()

    async def create_marriage_profile_image(self, marriage_data, user1, user2):
        start_time = time.time()

        cache_key = self.get_marriage_cache_key(marriage_data, user1, user2)
        cache_path = f"cache/profiles/marriage_{cache_key}.png"

        if os.path.exists(cache_path):
            elapsed = time.time() - start_time
            print(f"📸 Профиль брака из кэша за {elapsed:.2f}с")
            return cache_path

        if not os.path.exists(self.marriage_template):
            raise FileNotFoundError(f"Шаблон профиля брака не найден: {self.marriage_template}")

        template = self.get_background(self.marriage_template, self.TARGET_SIZE)
        img = template.copy()
        draw = ImageDraw.Draw(img, 'RGBA')

        font_large = self.get_font(self.font_roboto, 32)
        font_medium = self.get_font(self.font_roboto, 24)
        font_small = self.get_font(self.font_roboto, 12)

        avatar1 = await self.get_cached_avatar(user1, self.AVATAR_SIZE)
        if avatar1:
            avatar1_x, avatar1_y = self.figma_coords['avatar1']
            img.paste(avatar1, (avatar1_x, avatar1_y), avatar1)

        avatar2 = await self.get_cached_avatar(user2, self.AVATAR_SIZE)
        if avatar2:
            avatar2_x, avatar2_y = self.figma_coords['avatar2']
            img.paste(avatar2, (avatar2_x, avatar2_y), avatar2)

        name1_x, name1_y = self.figma_coords['name1']
        draw.text((name1_x, name1_y), truncate_text(user1.display_name, 20),
                  fill=(0, 0, 0), font=font_medium, anchor="mm")

        name2_x, name2_y = self.figma_coords['name2']
        draw.text((name2_x, name2_y), truncate_text(user2.display_name, 20),
                  fill=(0, 0, 0), font=font_medium, anchor="mm")

        balance = marriage_data['balance']
        total_minutes = marriage_data['total_minutes']
        created_at = marriage_data['created_at']
        last_month_paid = marriage_data['last_month_paid']

        created_date = datetime.strptime(created_at, '%Y-%m-%d %H:%M:%S')
        days_married = (datetime.now() - created_date).days

        if days_married == 0:
            days_str = "Сегодня"
        elif days_married == 1:
            days_str = "1 день"
        elif days_married < 5:
            days_str = f"{days_married} дня"
        else:
            days_str = f"{days_married} дней"

        hours = total_minutes // 60
        mins = total_minutes % 60
        time_str = f"{hours} ч {mins} мин" if hours > 0 else f"{mins} мин"

        last_paid = datetime.strptime(last_month_paid, '%Y-%m-%d %H:%M:%S')
        days_until_payment = 30 - (datetime.now() - last_paid).days
        payment_status = f"через {days_until_payment} д" if days_until_payment > 0 else "⚠️ Требуется оплата"

        balance_x, balance_y = self.figma_coords['balance']
        draw.text((balance_x, balance_y), f"{balance}", fill=(0, 0, 0), font=font_large, anchor="mm")

        time_x, time_y = self.figma_coords['time']
        draw.text((time_x, time_y), f"{time_str}", fill=(0, 0, 0), font=font_large, anchor="mm")

        days_x, days_y = self.figma_coords['days']
        draw.text((days_x, days_y), f"{days_str}", fill=(0, 0, 0), font=font_large, anchor="mm")

        payment_x, payment_y = self.figma_coords['payment']
        draw.text((payment_x, payment_y), f"оплата: {payment_status}", fill=(0, 0, 0), font=font_small, anchor="mm")

        img.save(cache_path, 'PNG', optimize=True)

        elapsed = time.time() - start_time
        print(f"✨ Новый профиль брака создан за {elapsed:.2f}с")

        return cache_path

    @commands.slash_command(name='профиль_брака', description='💞 Показать профиль брака')
    async def marriage_profile_image(self, interaction, user: disnake.Member = None):
        if not user:
            user = interaction.author

        await interaction.response.defer()

        try:
            marriage_data = await self.db.get_marriage_profile(user.id)

            if not marriage_data:
                return await interaction.followup.send(
                    "<:warn_meow:1483029877262258268> Пользователь не состоит в браке!",
                    ephemeral=True
                )

            user1 = await self.bot.fetch_user(marriage_data['user1_id'])
            user2 = await self.bot.fetch_user(marriage_data['user2_id'])

            image_path = await self.create_marriage_profile_image(marriage_data, user1, user2)

            file = disnake.File(image_path, filename=f'marriage_{user.id}.png')
            await interaction.followup.send(file=file)

        except FileNotFoundError as e:
            print(f"Ошибка: {e}")
            await interaction.followup.send(
                "<:warn_meow:1483029877262258268> Шаблон профиля брака не найден",
                ephemeral=True
            )
        except Exception as e:
            print(f"Ошибка при создании профиля брака: {e}")
            await interaction.followup.send(
                "<:warn_meow:1483029877262258268> Произошла ошибка",
                ephemeral=True
            )


def truncate_text(text, max_length=20):
    if len(text) > max_length:
        return text[:max_length - 3] + "..."
    return text


def setup(bot):
    bot.add_cog(MarriageProfileImage(bot))