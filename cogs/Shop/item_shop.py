# cogs/Shop/item_shop.py
import disnake
from disnake.ext import commands
import random
from typing import List, Optional
from .models import BOX_EMOJI, IMAGE_EMOJI, VIP_EMOJI, COIN_EMOJI, BACK_EMOJI, STAR_EMOJI

# ID ролей
IMAGE_ROLE_ID = 1483532348225224857  # Роль для отправки картинок
VIP_ROLE_ID = 1483532393355808924    # VIP роль

# Эмодзи для сообщений
WARN_EMOJI = "<:warn_meow:1483029877262258268>"

class ShopItem:
    """Класс для предметов в магазине"""
    def __init__(self, item_id: str, name: str, description: str, price: int, 
                 item_type: str, role_id: int = None, emoji: str = ""):
        self.item_id = item_id
        self.name = name
        self.description = description
        self.price = price
        self.item_type = item_type
        self.role_id = role_id
        self.emoji = emoji

# Список предметов
ITEMS = [
    ShopItem(
        "money_box",
        f"{BOX_EMOJI} Кейс с валютой",
        "Испытайте удачу! Случайный выигрыш от 50 до 600 монет",
        300,
        "box",
        emoji=BOX_EMOJI
    ),
    ShopItem(
        "image_role",
        f"{IMAGE_EMOJI} Роль @картинка",
        "Получите возможность отправлять изображения в любой канал",
        500,
        "role",
        IMAGE_ROLE_ID,
        emoji=IMAGE_EMOJI
    ),
    ShopItem(
        "vip_role",
        f"{VIP_EMOJI} Роль @VIP",
        "Особая роль для важных участников с дополнительными привилегиями",
        10000,
        "role",
        VIP_ROLE_ID,
        emoji=VIP_EMOJI
    )
]

class ItemShopView(disnake.ui.View):
    def __init__(self, cog):
        super().__init__(timeout=60)
        self.cog = cog
        self.message = None

    async def on_timeout(self):
        """Таймаут для главного меню — удаляем сообщение"""
        try:
            await self.message.delete()
        except:
            pass  # Если не получилось удалить (нет прав и т.д.)
    
    async def interaction_check(self, interaction: disnake.MessageInteraction) -> bool:
        """Проверка — только инициатор может нажимать кнопки"""
        # Проверяем, что это тот же пользователь, кто вызвал команду
        if interaction.message.interaction_metadata.user.id != interaction.author.id:
            embed = disnake.Embed(
                title=f"{WARN_EMOJI} Ошибка",
                description="Эта команда вызвана не вами! Используйте `/магазин` чтобы открыть свой магазин.",
                color=0x555D62
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return False
        return True
    
    @disnake.ui.button(label="Кейс с валютой (300 монет)", style=disnake.ButtonStyle.gray, row=0, emoji=BOX_EMOJI)
    async def money_box_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        item = next((i for i in ITEMS if i.item_id == "money_box"), None)
        if item:
            await self.show_purchase_confirmation(interaction, item)
    
    @disnake.ui.button(label="Роль @картинка (500 монет)", style=disnake.ButtonStyle.gray, row=0, emoji=IMAGE_EMOJI)
    async def image_role_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        item = next((i for i in ITEMS if i.item_id == "image_role"), None)
        if item:
            await self.show_purchase_confirmation(interaction, item)
    
    @disnake.ui.button(label="Роль @VIP (10000 монет)", style=disnake.ButtonStyle.gray, row=0, emoji=VIP_EMOJI)
    async def vip_role_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        item = next((i for i in ITEMS if i.item_id == "vip_role"), None)
        if item:
            await self.show_purchase_confirmation(interaction, item)
    
    @disnake.ui.button(label="Назад", style=disnake.ButtonStyle.grey, row=1, emoji=BACK_EMOJI)
    async def back_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        """Возврат в главное меню (v2-компоненты)"""
        # Импортируем и создаём главный контейнер
        from .shop_core import ShopCore
        # Получаем ког ShopCore
        shop_cog = self.cog
        container = shop_cog.create_main_container()
        await interaction.response.edit_message(components=[container])

    @disnake.ui.button(label="Закрыть", style=disnake.ButtonStyle.gray, row=1)
    async def close_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        """Закрыть меню"""
        await interaction.message.delete()
        await interaction.response.send_message(
            f"<:close_meow:1489236989923299348> Меню закрыто. Используйте `/магазин` чтобы открыть снова.",
            ephemeral=True
        )
    
    async def show_purchase_confirmation(self, interaction: disnake.MessageInteraction, item: ShopItem):
        """Показывает подтверждение покупки"""
        embed = disnake.Embed(
            title=f"**Покупка:** {item.name}",
            description=(
                f"{item.description}\n\n"
                f"**Цена:** {item.price} {COIN_EMOJI}\n\n"
                f"*Подтвердите покупку или отмените*"
            ),
            color=0xFF0084
        )
        
        view = PurchaseConfirmView(self.cog, item)
        # 👇 Редактируем существующее публичное сообщение
        await interaction.response.edit_message(embed=embed, view=view)
        view.message = await interaction.original_response()


class PurchaseConfirmView(disnake.ui.View):
    def __init__(self, cog, item: ShopItem):
        super().__init__(timeout=60)  # ← таймаут 60 секунд
        self.cog = cog
        self.item = item
        self.message = None  # для сохранения сообщения
    
    async def on_timeout(self):
        """Таймаут для главного меню — удаляем сообщение"""
        try:
            await self.message.delete()
        except:
            pass  # Если не получилось удалить (нет прав и т.д.)
    
    async def interaction_check(self, interaction: disnake.MessageInteraction) -> bool:
        """Проверка — только инициатор может нажимать кнопки"""
        if interaction.message.interaction_metadata.user.id != interaction.author.id:
            embed = disnake.Embed(
                title=f"{WARN_EMOJI} Ошибка",
                description="Это не ваша покупка! Используйте `/магазин` чтобы открыть свой магазин.",
                color=0x555D62
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return False
        return True
    
    @disnake.ui.button(emoji="<:check_meow:1483250735058780251>" , label="Подтвердить", style=disnake.ButtonStyle.gray)
    async def confirm_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        # Проверяем баланс
        user_data = await self.cog.db.get_user(interaction.author)
        if not user_data or user_data[1] < self.item.price:
            embed = disnake.Embed(
                color=0x555D62,
                title=f"{BACK_EMOJI} Ошибка",
                description=f"У вас недостаточно средств! Нужно **{self.item.price}** {COIN_EMOJI}"
            )
            # 👇 Ошибка — только для инициатора
            await interaction.response.edit_message(embed=embed, view=None)
            return
        
        # Списываем деньги
        await self.cog.db.update_money(interaction.author, -self.item.price)
        
        # Добавляем транзакцию на покупку
        await self.cog.db.add_transaction(
            interaction.author.id,
            -self.item.price,
            f"Покупка: {self.item.name}"
        )
        
        # Выдаем предмет и получаем результат
        result, win_amount = await self.give_item(interaction.author, self.item)
        
        # Если это кейс и был выигрыш, добавляем транзакцию на выигрыш
        if self.item.item_type == "box" and win_amount > 0:
            await self.cog.db.add_transaction(
                interaction.author.id,
                win_amount,
                f"Выигрыш из {self.item.name}"
            )
        
        embed = disnake.Embed(
            color=0xFF0084,
            title=f"{STAR_EMOJI} Покупка совершена!",
            description=result
        )
        
        # 👇 Результат видят все — публично
        await interaction.response.edit_message(embed=embed, view=None)
    
    @disnake.ui.button(emoji="<:closes_meow:1483250780625567925>",label="Отмена", style=disnake.ButtonStyle.grey)
    async def cancel_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        embed = disnake.Embed(
            color=0x555D62,
            title=f"{BACK_EMOJI} Отменено",
            description="Покупка отменена"
        )
        # 👇 Отмена видят все — публично
        await interaction.response.edit_message(embed=embed, view=None)
    
    async def give_item(self, member: disnake.Member, item: ShopItem) -> tuple:
        """
        Выдает предмет пользователю
        Возвращает (текст_результата, сумма_выигрыша)
        """
        
        if item.item_type == "role" and item.role_id:
            role = member.guild.get_role(item.role_id)
            if role:
                await member.add_roles(role)
                return (f"<:check_meow:1483250735058780251> Вам выдана роль {role.mention}!\n\n*Используйте её с умом*", 0)
            else:
                # Возвращаем деньги, если роль не найдена
                await self.cog.db.update_money(member, item.price)
                return (f"<:closes_meow:1483250780625567925> Роль не найдена на сервере! Деньги возвращены.", 0)
        
        elif item.item_type == "box":
            # Добавляем в инвентарь
            await self.cog.db.add_item(
                user_id=member.id,
                item_id=f"box_{random.randint(1000, 9999)}_{member.id}",
                item_type="box",
                source="purchase",
                item_data={"price": item.price, "min": 50, "max": 600}
            )
            
            return (f"{BOX_EMOJI} Кейс с валютой добавлен в инвентарь!\n"
                    f"Используйте `/инвентарь` чтобы открыть его.", 0)
        
        return (f"<:check_meow:1483250735058780251> Вы купили **{item.name}**!", 0)
    
    async def open_money_box(self, member: disnake.Member, box_price: int) -> tuple:
        """
        Открывает кейс с валютой
        Возвращает (текст_результата, сумма_выигрыша)
        """
        # Базовая сумма выигрыша
        win_amount = random.randint(50, 600)
        
        # Проверяем на джекпот (2% шанс)
        if random.random() < 0.02:
            jackpot = random.randint(300, 400)
            total_win = win_amount + jackpot
            
            # Начисляем общий выигрыш
            await self.cog.db.update_money(member, total_win)
            
            return (
                f"<:star1_meow:1483237646938542163> **ДЖЕКПОТ!**\n\n"
                f"💰 Выигрыш: {win_amount} {COIN_EMOJI}\n"
                f"🎁 Бонус: +{jackpot} {COIN_EMOJI}\n"
                f"✨ **Итого: {total_win} {COIN_EMOJI}**\n\n"
                f"*Поздравляем с удачей!*",
                total_win
            )
        
        # Обычный выигрыш
        await self.cog.db.update_money(member, win_amount)
        
        # Определяем результат относительно цены
        if win_amount > box_price * 0.7:
            result_emoji = "🌟"
        elif win_amount > box_price * 0.4:
            result_emoji = "⭐"
        else:
            result_emoji = "✨"
        
        return (
            f"{result_emoji} **Вам выпало:** {win_amount} {COIN_EMOJI}\n\n"
            f"*Кейс стоил {box_price} {COIN_EMOJI}*",
            win_amount
        )


def setup(bot):
    pass