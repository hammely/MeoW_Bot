# cogs/Inventory/inventory_core.py
import disnake
from disnake.ext import commands
import random
import json

WARN_EMOJI = "<:warn_meow:1483029877262258268>"
CHECK_EMOJI = "<:check_meow:1483250735058780251>"
COIN_EMOJI = "<:coin_meow:1483235621781635094>"
BOX_EMOJI = "<:gift_meow:1483243622735544350>"
STAR_EMOJI = "<:star1_meow:1483237646938542163>"
BACK_EMOJI = "<:left_meow:1483246493811998944>"
CLOSES_EMOJI = "<:closes_meow:1483250780625567925>"


class InventoryCore(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    async def create_inventory_embed(self, interaction, items):
        if not items:
            return disnake.Embed(
                title=f"{STAR_EMOJI} Инвентарь",
                description="У вас пока нет предметов. Загляните в магазин!",
                color=0xFF0084
            )

        roles = []
        boxes = []

        for item in items:
            item_type = item[3]
            if item_type == 'role':
                roles.append(item)
            elif item_type == 'box':
                boxes.append(item)

        embed = disnake.Embed(
            title=f"{STAR_EMOJI} Инвентарь {interaction.author.display_name}",
            color=0xFF0084
        )

        if roles:
            role_text = ""
            for role in roles[:5]:
                try:
                    role_id = int(role[2].replace('role_', ''))
                except ValueError:
                    continue
                guild_role = interaction.guild.get_role(role_id)
                role_name = guild_role.name if guild_role else "Неизвестная роль"
                status = "●" if role[7] else "○"
                role_text += f"{status} {role_name}\n"

            embed.add_field(name=f"Роли ({len(roles)})", value=role_text or "Нет", inline=False)

        if boxes:
            embed.add_field(name=f"Кейсы ({len(boxes)})", value="Выберите кейс в меню ниже", inline=False)

        embed.set_footer(text="Выберите предмет в меню ниже")

        return embed

    @commands.slash_command(name='инвентарь', description='🎒 Открыть инвентарь')
    async def inventory(self, interaction: disnake.AppCmdInter):
        items = await self.db.get_user_inventory(interaction.author.id)
        embed = await self.create_inventory_embed(interaction, items)

        if not items:
            return await interaction.response.send_message(embed=embed, ephemeral=False)

        view = InventoryView(self, interaction.author.id, items, interaction.guild)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=False)
        view.message = await interaction.original_response()


class InventoryView(disnake.ui.View):
    def __init__(self, cog, user_id, items, guild):
        super().__init__(timeout=60)
        self.cog = cog
        self.user_id = user_id
        self.items = items
        self.guild = guild
        self.message = None
        self.add_item(ItemSelect(cog, user_id, items, guild))

    async def on_timeout(self):
        if self.message:
            try:
                await self.message.delete()
            except:
                pass

    async def interaction_check(self, interaction: disnake.MessageInteraction) -> bool:
        if interaction.author.id != self.user_id:
            embed = disnake.Embed(
                title=f"{WARN_EMOJI} Ошибка",
                description="Это чужой инвентарь! Используйте `/инвентарь` чтобы открыть свой.",
                color=0x555D62
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return False
        return True

    @disnake.ui.button(emoji=CLOSES_EMOJI, label="Закрыть", style=disnake.ButtonStyle.gray, row=2)
    async def close_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        embed = disnake.Embed(
            color=0x555D62,
            title=f"{BACK_EMOJI} Закрыто",
            description="Инвентарь закрыт"
        )
        await interaction.response.edit_message(embed=embed, view=None)

    @disnake.ui.button(label="Назад", style=disnake.ButtonStyle.gray, emoji=BACK_EMOJI, row=2)
    async def back_button(self, button: disnake.ui.Button, interaction: disnake.MessageInteraction):
        await self.refresh_inventory(interaction)

    async def refresh_inventory(self, interaction):
        items = await self.cog.db.get_user_inventory(self.user_id)
        embed = await self.cog.create_inventory_embed(interaction, items)

        if not items:
            await interaction.response.edit_message(embed=embed, view=None)
        else:
            new_view = InventoryView(self.cog, self.user_id, items, self.guild)
            await interaction.response.edit_message(embed=embed, view=new_view)
            new_view.message = interaction.message


class ItemSelect(disnake.ui.Select):
    def __init__(self, cog, user_id, items, guild):
        self.cog = cog
        self.user_id = user_id
        self.guild = guild

        options = []
        for item in items[:25]:
            item_id = item[2]
            item_type = item[3]

            if item_type == 'box':
                label = "Кейс с валютой"
                description = "Нажмите чтобы открыть"
                emoji = BOX_EMOJI
            elif item_type == 'role':
                role_id = int(item_id.replace('role_', ''))
                guild_role = self.guild.get_role(role_id)
                role_name = guild_role.name if guild_role else "Неизвестная роль"
                status = "● активно" if item[7] else "○ скрыто"
                label = f"{role_name[:20]}"
                description = status
                emoji = "<:role_meow:1483237065922445353>"
            else:
                continue

            options.append(
                disnake.SelectOption(
                    label=label,
                    value=f"{item_type}|{item_id}",
                    description=description[:50],
                    emoji=emoji
                )
            )

        if not options:
            options.append(
                disnake.SelectOption(
                    label="Нет предметов",
                    value="empty",
                    description="Инвентарь пуст",
                    emoji=CLOSES_EMOJI,
                    default=True
                )
            )

        super().__init__(
            placeholder="Выберите предмет...",
            options=options,
            min_values=1,
            max_values=1
        )

    async def callback(self, interaction: disnake.MessageInteraction):
        if self.values[0] == "empty":
            return await interaction.response.defer()

        item_type, item_id = self.values[0].split('|')

        if item_type == 'box':
            await self.open_box(interaction, item_id)
        elif item_type == 'role':
            await self.toggle_role(interaction, item_id)

    async def open_box(self, interaction, item_id):
        items = await self.cog.db.get_user_inventory(self.user_id)
        box_item = None
        for item in items:
            if item[2] == item_id:
                box_item = item
                break

        if not box_item:
            return await interaction.response.send_message(f"{WARN_EMOJI} Кейс не найден!", ephemeral=True)

        item_data = json.loads(box_item[5]) if box_item[5] else {}
        box_price = item_data.get('price', 300)

        win_amount = random.randint(50, 600)

        if random.random() < 0.02:
            jackpot = random.randint(300, 400)
            total_win = win_amount + jackpot
            await self.cog.db.update_money(interaction.author, total_win)

            result_text = (
                f"{STAR_EMOJI} **ДЖЕКПОТ!**\n\n"
                f"💰 Выигрыш: {win_amount} {COIN_EMOJI}\n"
                f"🎁 Бонус: +{jackpot} {COIN_EMOJI}\n"
                f"✨ **Итого: {total_win} {COIN_EMOJI}**"
            )
        else:
            await self.cog.db.update_money(interaction.author, win_amount)
            result_text = f"{STAR_EMOJI} **Вам выпало:** {win_amount} {COIN_EMOJI}"

        await self.cog.db.remove_item(self.user_id, item_id)

        await self.cog.db.add_transaction(
            self.user_id,
            win_amount,
            "Открытие кейса"
        )

        embed = disnake.Embed(
            title=f"{BOX_EMOJI} Открытие кейса",
            description=result_text,
            color=0xFF0084
        )

        items = await self.cog.db.get_user_inventory(self.user_id)
        new_embed = await self.cog.create_inventory_embed(interaction, items)
        new_view = InventoryView(self.cog, self.user_id, items, self.guild)

        await interaction.response.edit_message(embed=new_embed, view=new_view)
        new_view.message = interaction.message

        await interaction.followup.send(embed=embed)

    async def toggle_role(self, interaction, item_id):
        role_id = int(item_id.replace('role_', ''))
        guild_role = self.guild.get_role(role_id)

        if not guild_role:
            return await interaction.response.send_message(f"{WARN_EMOJI} Роль не найдена на сервере!", ephemeral=True)

        member = interaction.guild.get_member(self.user_id)
        if not member:
            return await interaction.response.send_message(f"{WARN_EMOJI} Вы не на сервере!", ephemeral=True)

        items = await self.cog.db.get_user_inventory(self.user_id)
        current_active = None
        for item in items:
            if item[2] == item_id:
                current_active = item[7]
                break

        if current_active is None:
            return await interaction.response.send_message(f"{WARN_EMOJI} Предмет не найден!", ephemeral=True)

        new_status = not current_active

        try:
            if new_status:
                await member.add_roles(guild_role)
                await self.cog.db.toggle_role_visibility(self.user_id, role_id, True)
            else:
                await member.remove_roles(guild_role)
                await self.cog.db.toggle_role_visibility(self.user_id, role_id, False)
        except disnake.Forbidden:
            return await interaction.response.send_message(
                f"{WARN_EMOJI} У бота нет прав для управления этой ролью!",
                ephemeral=True
            )

        items = await self.cog.db.get_user_inventory(self.user_id)
        new_embed = await self.cog.create_inventory_embed(interaction, items)
        new_view = InventoryView(self.cog, self.user_id, items, self.guild)

        await interaction.response.edit_message(embed=new_embed, view=new_view)
        new_view.message = interaction.message


def setup(bot):
    bot.add_cog(InventoryCore(bot))