# cogs/Shop/shop_core.py
import asyncio
import disnake
from disnake.ext import commands, tasks
from disnake.ui import Container, Section, TextDisplay, Button, Separator
from datetime import datetime, timedelta

from .models import ShopData
from .role_shop import RoleShopView, CreateRoleModal
from .role_management import (
    RenameRoleModal, ChangeColorModal, SetPriceModal,
    GiveRoleModal, TakeRoleModal, create_management_container
)

from utils.emojis import (
    COIN_EMOJI, BACK_EMOJI, STAR_EMOJI, SPARKLES_EMOJI,
    ROLE_EMOJI, GIFT_EMOJI, BOX_EMOJI, IMAGE_EMOJI,
    VIP_EMOJI, POINT_EMOJI, CLOSE_EMOJI, WARN_EMOJI,
    CHECK_EMOJI
)


class ShopCore(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        self.shop_data = ShopData(self.db)
        self._ready = False
        self.message_tasks = {}

    async def cog_load(self):
        await self.initialize()

    async def initialize(self):
        try:
            await self.shop_data.load_data()
            self._ready = True
            self.check_monthly_fees.start()
            print("✅ ShopCore: данные загружены, задача запущена")
        except Exception as e:
            print(f"⚠️ ShopCore: ошибка при загрузке данных: {e}")
            asyncio.create_task(self._retry_initialize())

    async def _retry_initialize(self):
        await asyncio.sleep(10)
        await self.initialize()

    def cog_unload(self):
        if self.check_monthly_fees.is_running():
            self.check_monthly_fees.cancel()

    @tasks.loop(hours=24)
    async def check_monthly_fees(self):
        if not self._ready:
            return
        for guild in self.bot.guilds:
            try:
                for owner_id, roles in list(self.shop_data.user_roles.items()):
                    member = guild.get_member(owner_id)
                    if not member:
                        continue
                    user_data = await self.db.get_user(member)
                    balance = user_data[1] if user_data else 0
                    for role in roles[:]:
                        last_paid = datetime.fromtimestamp(role.last_paid)
                        if datetime.now() - last_paid > timedelta(days=30):
                            fee = int(role.price * 0.1)
                            if balance >= fee:
                                await self.db.update_money(member, -fee)
                                role.last_paid = datetime.now().timestamp()
                                await self.shop_data.update_role(role)
                                try:
                                    embed = disnake.Embed(
                                        color=0xFF0084,
                                        title=f"{COIN_EMOJI} Ежемесячная плата",
                                        description=f"За роль **{role.name}** списано {fee} {COIN_EMOJI}"
                                    )
                                    await member.send(embed=embed)
                                except:
                                    pass
                            else:
                                guild_role = guild.get_role(role.role_id)
                                if guild_role:
                                    await member.remove_roles(guild_role)
                                await self.shop_data.remove_user_role(role.role_id, owner_id)
                                try:
                                    embed = disnake.Embed(
                                        color=0x555D62,
                                        title=f"{BACK_EMOJI} Роль удалена",
                                        description=f"Роль **{role.name}** удалена из-за недостатка средств"
                                    )
                                    await member.send(embed=embed)
                                except:
                                    pass
            except Exception as e:
                print(f"❌ Ошибка при проверке платы на сервере {guild.name}: {e}")
        if self._ready:
            await self.shop_data.load_data()

    @check_monthly_fees.before_loop
    async def before_monthly_fees(self):
        await self.bot.wait_until_ready()
        print("🔄 Задача check_monthly_fees готова к работе")

    @commands.slash_command(name='магазин', description='🛒 Открыть магазин')
    async def shop(self, interaction: disnake.AppCmdInter):
        await interaction.response.send_message(
            components=[self.create_main_container()],
            ephemeral=False
        )

    def create_main_container(self) -> Container:
        return Container(
            Section(
                TextDisplay(content=f"{SPARKLES_EMOJI} **Добро пожаловать в магазин!**"),
                TextDisplay(content=f"Выберите категорию"),
                accessory=Button(
                    label="Закрыть",
                    custom_id="close_shop",
                    emoji=CLOSE_EMOJI,
                    style=disnake.ButtonStyle.gray
                )
            ),
            Separator(divider=True, spacing=disnake.SeparatorSpacing.large),
            Section(
                TextDisplay(content=f"{ROLE_EMOJI} **Кастомные роли**"),
                TextDisplay(content=(
                    f"{POINT_EMOJI} Создайте свою уникальную роль\n"
                    f"{POINT_EMOJI} Выставляйте на продажу\n"
                    f"{POINT_EMOJI} Покупайте роли других\n"
                    f"{POINT_EMOJI} Меняйте цвет и название\n"
                    "*Ежемесячная плата — 10% от стоимости*"
                )),
                accessory=Button(
                    label="К ролям",
                    custom_id="goto_roles",
                    emoji=ROLE_EMOJI,
                    style=disnake.ButtonStyle.gray
                )
            ),
            Separator(divider=False, spacing=disnake.SeparatorSpacing.small),
            Section(
                TextDisplay(content=f"{GIFT_EMOJI} **Предметы**"),
                TextDisplay(content=(
                    f"{BOX_EMOJI} Кейс с валютой — испытайте удачу!\n"
                    f"{IMAGE_EMOJI} Роль @картинка — отправляйте изображения\n"
                    f"{VIP_EMOJI} VIP-статус — особые привилегии\n"
                    "*Все предметы выдаются мгновенно*"
                )),
                accessory=Button(
                    label="К предметам",
                    custom_id="goto_items",
                    emoji=GIFT_EMOJI,
                    style=disnake.ButtonStyle.gray
                )
            ),
            accent_colour=disnake.Colour(0xFF0084),
            spoiler=False
        )

    def create_items_container(self) -> Container:
        return Container(
            Section(
                TextDisplay(content=f"{GIFT_EMOJI} **Магазин предметов**"),
                TextDisplay(content=(
                    "**Полезные предметы для вашего аккаунта**\n\n"
                    "*Все предметы выдаются мгновенно после покупки*"
                )),
                accessory=Button(
                    label="Назад",
                    custom_id="back_to_main",
                    emoji=BACK_EMOJI,
                    style=disnake.ButtonStyle.gray
                )
            ),
            Separator(divider=True, spacing=disnake.SeparatorSpacing.large),
            Section(
                TextDisplay(content=f"{BOX_EMOJI} **Кейс с валютой** — 300 {COIN_EMOJI}"),
                TextDisplay(content="Испытайте удачу! Случайный выигрыш от 50 до 600 монет"),
                accessory=Button(
                    label="Купить",
                    custom_id="buy_money_box",
                    style=disnake.ButtonStyle.gray
                )
            ),
            Separator(divider=False, spacing=disnake.SeparatorSpacing.small),
            Section(
                TextDisplay(content=f"{IMAGE_EMOJI} **Роль @картинка** — 500 {COIN_EMOJI}"),
                TextDisplay(content="Отправляйте изображения в любой канал"),
                accessory=Button(
                    label="Купить",
                    custom_id="buy_image_role",
                    style=disnake.ButtonStyle.gray
                )
            ),
            Separator(divider=False, spacing=disnake.SeparatorSpacing.small),
            Section(
                TextDisplay(content=f"{VIP_EMOJI} **VIP-статус** — 10000 {COIN_EMOJI}"),
                TextDisplay(content="Особая роль для важных участников"),
                accessory=Button(
                    label="Купить",
                    custom_id="buy_vip_role",
                    style=disnake.ButtonStyle.gray
                )
            ),
            accent_colour=disnake.Colour(0xFF0084)
        )

    # ==================== ОБРАБОТЧИК КНОПОК ====================

    @commands.Cog.listener()
    async def on_button_click(self, interaction: disnake.MessageInteraction):
        custom_id = interaction.component.custom_id
        if not custom_id:
            return

        # ✅ Сначала проверяем, что кнопка относится к магазину
        shop_prefixes = (
            "goto_roles", "goto_items", "back_to_main", "close_shop",
            "create_role", "my_roles", "buy_role_menu", "buy_role_",
            "manage_role_", "remove_role_", "forsale_page_",
            "buy_money_box", "buy_image_role", "buy_vip_role",
        )
        if not (custom_id in shop_prefixes or custom_id.startswith(shop_prefixes)):
            return

        if interaction.message.id in self.message_tasks:
            self.message_tasks[interaction.message.id].cancel()
            del self.message_tasks[interaction.message.id]

        # ✅ Теперь проверка владельца — только для кнопок магазина
        if interaction.message.interaction_metadata:
            if interaction.message.interaction_metadata.user.id != interaction.author.id:
                await interaction.response.send_message(
                    f"{WARN_EMOJI} Это не ваше сообщение! Используйте `/магазин`.",
                    ephemeral=True
                )
                return

        if custom_id == "goto_roles":
            role_view = RoleShopView(self)
            container = role_view.main_menu()
            await interaction.response.edit_message(components=[container])

        elif custom_id == "goto_items":
            await interaction.response.edit_message(components=[self.create_items_container()])

        elif custom_id == "back_to_main":
            await interaction.response.edit_message(components=[self.create_main_container()])

        elif custom_id == "close_shop":
            await interaction.message.delete()
            await interaction.response.send_message(
                f"{CLOSE_EMOJI} Магазин закрыт. Используйте `/магазин` чтобы открыть снова.",
                ephemeral=True
            )

        elif custom_id == "create_role":
            modal = CreateRoleModal(self)
            await interaction.response.send_modal(modal)

        elif custom_id == "my_roles":
            role_view = RoleShopView(self)
            container = await role_view.my_roles_list(interaction)
            await interaction.response.edit_message(components=[container])

        elif custom_id == "buy_role_menu":
            role_view = RoleShopView(self)
            container = await role_view.for_sale_list(interaction)
            await interaction.response.edit_message(components=[container])

        elif custom_id.startswith("buy_role_"):
            role_id = int(custom_id.replace("buy_role_", ""))
            await self._handle_buy_role(interaction, role_id)

        elif custom_id.startswith("manage_role_"):
            role_id = int(custom_id.replace("manage_role_", ""))
            await self._handle_manage_role(interaction, role_id)

        elif custom_id.startswith("remove_role_"):
            role_id = int(custom_id.replace("remove_role_", ""))
            await self._handle_remove_role(interaction, role_id)

        elif custom_id.startswith("forsale_page_"):
            page = int(custom_id.replace("forsale_page_", ""))
            role_view = RoleShopView(self)
            container = await role_view.for_sale_list(interaction, page=page)
            await interaction.response.edit_message(components=[container])

        elif custom_id == "buy_money_box":
            await self._send_purchase_confirm(interaction, "money_box")

        elif custom_id == "buy_image_role":
            await self._send_purchase_confirm(interaction, "image_role")

        elif custom_id == "buy_vip_role":
            await self._send_purchase_confirm(interaction, "vip_role")

        elif custom_id.startswith("noop"):
            await interaction.response.defer()

        await self._schedule_message_deletion(interaction.message)

    # ==================== ОБРАБОТЧИК ВЫПАДАЮЩИХ СПИСКОВ ====================

    @commands.Cog.listener()
    async def on_dropdown(self, interaction: disnake.MessageInteraction):
        custom_id = interaction.component.custom_id
        if not custom_id:
            return

        # ✅ Сначала проверяем, что это селект магазина
        if not custom_id.startswith("manage_role_action_"):
            return

        if interaction.message.id in self.message_tasks:
            self.message_tasks[interaction.message.id].cancel()
            del self.message_tasks[interaction.message.id]

        if interaction.message.interaction_metadata:
            if interaction.message.interaction_metadata.user.id != interaction.author.id:
                await interaction.response.send_message(
                    f"{WARN_EMOJI} Это не ваше меню управления!",
                    ephemeral=True
                )
                return

        role_id = int(custom_id.replace("manage_role_action_", ""))
        action = interaction.values[0]

        role_data = await self.shop_data.get_role_by_id(role_id)
        if not role_data:
            await interaction.response.send_message(f"{WARN_EMOJI} Роль не найдена!", ephemeral=True)
            return

        if action == "rename":
            modal = RenameRoleModal(self, role_data)
            await interaction.response.send_modal(modal)

        elif action == "recolor":
            modal = ChangeColorModal(self, role_data)
            await interaction.response.send_modal(modal)

        elif action == "sell":
            modal = SetPriceModal(self, role_data)
            await interaction.response.send_modal(modal)

        elif action == "unsell":
            await self.shop_data.remove_from_sale(role_id)
            await interaction.response.send_message(
                f"{CHECK_EMOJI} Роль снята с продажи!",
                ephemeral=True
            )

        elif action == "give":
            modal = GiveRoleModal(self, role_data)
            await interaction.response.send_modal(modal)

        elif action == "take":
            modal = TakeRoleModal(self, role_data)
            await interaction.response.send_modal(modal)

        elif action == "delete":
            if interaction.guild:
                guild_role = interaction.guild.get_role(role_id)
                if guild_role:
                    await guild_role.delete()
                await self.shop_data.remove_user_role(role_id, role_data.owner_id)
                await interaction.response.send_message(
                    f"{CHECK_EMOJI} Роль удалена!",
                    ephemeral=True
                )

        await self._schedule_message_deletion(interaction.message)

    # ==================== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ====================

    async def _send_purchase_confirm(self, interaction: disnake.MessageInteraction, item_id: str):
        from .item_shop import ITEMS, PurchaseConfirmView
        item = next((i for i in ITEMS if i.item_id == item_id), None)
        if item:
            view = PurchaseConfirmView(self, item)
            await interaction.response.send_message(
                embed=disnake.Embed(
                    title=f"Покупка: {item.name}",
                    description=f"{item.description}\n\nЦена: {item.price} {COIN_EMOJI}",
                    color=0xFF0084
                ),
                view=view,
                ephemeral=True
            )

    async def _handle_buy_role(self, interaction: disnake.MessageInteraction, role_id: int):
        if interaction.guild is None:
            return

        role = self.shop_data.roles_for_sale.get(role_id)
        if not role:
            await interaction.response.send_message(
                f"{WARN_EMOJI} Эта роль больше не доступна!",
                ephemeral=True
            )
            return

        user_data = await self.db.get_user(interaction.author)
        if not user_data or user_data[1] < role.price:
            await interaction.response.send_message(
                f"{WARN_EMOJI} Недостаточно средств! Нужно {role.price} {COIN_EMOJI}",
                ephemeral=True
            )
            return

        guild_role = interaction.guild.get_role(role.role_id)
        seller = interaction.guild.get_member(role.owner_id)
        if not guild_role or not seller:
            await interaction.response.send_message(
                f"{WARN_EMOJI} Роль или продавец не найдены!",
                ephemeral=True
            )
            return

        await self.db.update_money(interaction.author, -role.price)
        seller_share = int(role.price * 0.95)
        await self.db.update_money(seller, seller_share)

        if isinstance(interaction.author, disnake.Member):
            await interaction.author.add_roles(guild_role)

        role.sales_count += 1
        await self.shop_data.update_role(role)
        await self.shop_data.add_to_history(role.role_id, interaction.author.id, "buy", role.price)

        await self.db.add_item(
            user_id=interaction.author.id,
            item_id=f"role_{role.role_id}",
            item_type="role",
            owner_id=role.owner_id,
            source="purchase",
            item_data={"name": role.name, "color": role.color, "price": role.price}
        )

        await self.db.add_transaction(
            interaction.author.id, -role.price,
            f"Покупка роли {role.name} у {seller.display_name}"
        )
        await self.db.add_transaction(
            seller.id, seller_share,
            f"Продажа роли {role.name} пользователю {interaction.author.display_name}"
        )

        await interaction.response.send_message(
            f"{CHECK_EMOJI} Роль {guild_role.mention} куплена за {role.price} {COIN_EMOJI}!",
            ephemeral=True
        )

    async def _handle_manage_role(self, interaction: disnake.MessageInteraction, role_id: int):
        if interaction.guild is None:
            return

        role_data = await self.shop_data.get_role_by_id(role_id)
        if not role_data:
            await interaction.response.send_message(
                f"{WARN_EMOJI} Роль не найдена!",
                ephemeral=True
            )
            return

        guild_role = interaction.guild.get_role(role_id)
        container = create_management_container(self, role_data, guild_role)

        await interaction.response.edit_message(components=[container])

    async def _handle_remove_role(self, interaction: disnake.MessageInteraction, role_id: int):
        await self.db.remove_item(interaction.author.id, f"role_{role_id}")

        if interaction.guild and isinstance(interaction.author, disnake.Member):
            guild_role = interaction.guild.get_role(role_id)
            if guild_role and guild_role in interaction.author.roles:
                await interaction.author.remove_roles(guild_role)

        await interaction.response.send_message(
            f"{CHECK_EMOJI} Роль удалена из вашего инвентаря!",
            ephemeral=True
        )

    async def _schedule_message_deletion(self, message: disnake.Message, delay: int = 15):
        async def delete_later():
            await asyncio.sleep(delay)
            try:
                await message.delete()
            except:
                pass

        if message.id in self.message_tasks:
            self.message_tasks[message.id].cancel()

        task = asyncio.create_task(delete_later())
        self.message_tasks[message.id] = task

    def cog_unload(self):
        if self.check_monthly_fees.is_running():
            self.check_monthly_fees.cancel()
        for task in self.message_tasks.values():
            task.cancel()
        self.message_tasks.clear()


def setup(bot):
    bot.add_cog(ShopCore(bot))