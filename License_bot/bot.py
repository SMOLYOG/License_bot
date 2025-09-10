import discord
from discord.ext import commands, tasks
from discord import app_commands
import json
import uuid
import asyncio
import aiofiles
from datetime import datetime, timedelta
import os
import logging
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration - YOU CAN UPDATE THESE VALUES!
CONFIG = {
    "guild_id": int(os.getenv("GUILD_ID", "1390447886801567999")),  # Replace with your Discord server ID
    "admin_role_name": os.getenv("ADMIN_ROLE_NAME", "DEV"),  # Replace with your admin role name (case sensitive)
    "bot_name": os.getenv("BOT_NAME", "License Bot")
}

# Data file path
DATA_FILE = "licenses.json"

async def safe_response(interaction: discord.Interaction, content: str | None = None, embed: discord.Embed | None = None, ephemeral: bool = True):
    """Safely send a response to Discord interaction with fallback handling"""
    try:
        if interaction.response.is_done():
            if content:
                await interaction.followup.send(content, ephemeral=ephemeral)
            else:
                await interaction.followup.send(embed=embed, ephemeral=ephemeral)
        else:
            if content:
                await interaction.response.send_message(content, ephemeral=ephemeral)
            else:
                await interaction.response.send_message(embed=embed, ephemeral=ephemeral)
    except discord.NotFound:
        # Interaction expired, try to send DM to user
        try:
            if content:
                await interaction.user.send(content)
            else:
                await interaction.user.send(embed=embed)
            logger.info(f"Sent message via DM to {interaction.user} - interaction expired")
        except:
            logger.error(f"Could not send message to {interaction.user} - interaction expired and DM failed")
    except discord.HTTPException as e:
        # Already acknowledged or other Discord API errors
        logger.error(f"Discord API error: {e}")
    except Exception as e:
        logger.error(f"Error sending interaction response: {e}")

async def modal_response(interaction: discord.Interaction, content: str | None = None, embed: discord.Embed | None = None, ephemeral: bool = True):
    """Safe response for modals - always uses followup since modal already acknowledged interaction"""
    try:
        if content:
            await interaction.followup.send(content, ephemeral=ephemeral)
        else:
            await interaction.followup.send(embed=embed, ephemeral=ephemeral)
    except discord.NotFound:
        # Interaction expired, try to send DM to user
        try:
            if content:
                await interaction.user.send(content)
            else:
                await interaction.user.send(embed=embed)
            logger.info(f"Sent message via DM to {interaction.user} - interaction expired")
        except:
            logger.error(f"Could not send message to {interaction.user} - interaction expired and DM failed")
    except discord.HTTPException as e:
        logger.error(f"Discord API error in modal: {e}")
        # Try DM as fallback
        try:
            if content:
                await interaction.user.send(content)
            else:
                await interaction.user.send(embed=embed)
            logger.info(f"Sent via DM after Discord API error")
        except:
            logger.error(f"Could not send DM after Discord API error")
    except Exception as e:
        logger.error(f"Error sending modal response: {e}")

class LicenseBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        intents.members = True
        
        super().__init__(
            command_prefix='!',
            intents=intents,
            help_command=None
        )
        
        self.license_data = {
            "license_types": {},  # name: role_name
            "licenses": {}  # key: {type, duration, status, activation_date, expiry_date, user_id}
        }

    async def setup_hook(self):
        """Called when the bot is starting up"""
        await self.load_data()
        logger.info("Bot setup completed")

    async def on_ready(self):
        """Called when the bot is ready"""
        logger.info(f'{self.user} has connected to Discord!')
        await self.tree.sync()
        logger.info("Commands synced successfully")
        
        # Start background task
        if not self.check_expired_licenses.is_running():
            self.check_expired_licenses.start()

    async def load_data(self):
        """Load license data from JSON file"""
        try:
            if os.path.exists(DATA_FILE):
                async with aiofiles.open(DATA_FILE, 'r') as f:
                    content = await f.read()
                    self.license_data = json.loads(content)
                logger.info("License data loaded successfully")
            else:
                await self.save_data()
                logger.info("Created new license data file")
        except Exception as e:
            logger.error(f"Error loading data: {e}")

    async def save_data(self):
        """Save license data to JSON file"""
        try:
            async with aiofiles.open(DATA_FILE, 'w') as f:
                await f.write(json.dumps(self.license_data, indent=2, default=str))
        except Exception as e:
            logger.error(f"Error saving data: {e}")

    def is_admin(self, user: discord.User | discord.Member) -> bool:
        """Check if user has admin role"""
        if not isinstance(user, discord.Member):
            return False
        return any(role.name == CONFIG["admin_role_name"] for role in user.roles)

    def parse_duration(self, duration_str: str) -> int:
        """Parse duration string to seconds"""
        durations = {
            "3d": 3 * 24 * 60 * 60,
            "7d": 7 * 24 * 60 * 60,
            "30d": 30 * 24 * 60 * 60,
            "lifetime": -1
        }
        return durations.get(duration_str, 0)

    @tasks.loop(minutes=1)
    async def check_expired_licenses(self):
        """Background task to check for expired licenses"""
        try:
            current_time = datetime.now()
            expired_licenses = []
            
            for key, license_info in self.license_data["licenses"].items():
                if (license_info["status"] == "active" and 
                    license_info.get("expiry_date") and 
                    license_info["expiry_date"] != "lifetime"):
                    
                    expiry_date = datetime.fromisoformat(license_info["expiry_date"])
                    if current_time > expiry_date:
                        expired_licenses.append(key)
            
            # Process expired licenses
            for key in expired_licenses:
                license_info = self.license_data["licenses"][key]
                user_id = license_info.get("user_id")
                license_type = license_info.get("type")
                
                # Update license status
                self.license_data["licenses"][key]["status"] = "expired"
                
                # Remove role from user
                if user_id and license_type in self.license_data["license_types"]:
                    guild = self.get_guild(CONFIG["guild_id"])
                    if guild:
                        user = guild.get_member(int(user_id))
                        role_name = self.license_data["license_types"][license_type]
                        role = discord.utils.get(guild.roles, name=role_name)
                        
                        if user and role and role in user.roles:
                            await user.remove_roles(role)
                            logger.info(f"Removed role {role.name} from {user.name} - license expired")
                
                logger.info(f"License {key} expired for user {user_id}")
            
            if expired_licenses:
                await self.save_data()
                
        except Exception as e:
            logger.error(f"Error in background task: {e}")

# Create bot instance
bot = LicenseBot()

# License Type Dropdown for Generator
class LicenseTypeSelect(discord.ui.Select):
    def __init__(self):
        license_types = list(bot.license_data["license_types"].keys())
        if not license_types:
            license_types = ["No license types available"]
        
        options = [
            discord.SelectOption(
                label=license_type,
                description=f"Generate {license_type} license"
            ) for license_type in license_types[:25]  # Discord limit
        ]
        
        super().__init__(placeholder="Choose a license type...", options=options)

    async def callback(self, interaction: discord.Interaction):
        if not bot.is_admin(interaction.user):
            await interaction.response.send_message("❌ You don't have permission to use this.", ephemeral=True)
            return
            
        selected_type = self.values[0]
        if selected_type == "No license types available":
            await interaction.response.send_message("❌ No license types configured. Use `/add_license_type` first.", ephemeral=True)
            return
            
        # Show duration selection
        view = DurationSelectView(selected_type)
        await interaction.response.send_message("⏰ Choose license duration:", view=view, ephemeral=True)

# Duration Selection Dropdown
class DurationSelect(discord.ui.Select):
    def __init__(self, license_type: str):
        self.license_type = license_type
        
        options = [
            discord.SelectOption(label="3 Days", value="3d", emoji="📅"),
            discord.SelectOption(label="7 Days", value="7d", emoji="📅"),
            discord.SelectOption(label="30 Days", value="30d", emoji="📅"),
            discord.SelectOption(label="Lifetime", value="lifetime", emoji="♾️"),
            discord.SelectOption(label="Custom", value="custom", emoji="🕐")
        ]
        
        super().__init__(placeholder="Choose duration...", options=options)

    async def callback(self, interaction: discord.Interaction):
        duration = self.values[0]
        
        if duration == "custom":
            modal = CustomDurationModal(self.license_type)
            await interaction.response.send_modal(modal)
        else:
            await self.generate_license(interaction, self.license_type, duration)
    
    async def generate_license(self, interaction: discord.Interaction, license_type: str, duration: str):
        # Generate UUID license key
        license_key = str(uuid.uuid4())
        
        # Store license data
        bot.license_data["licenses"][license_key] = {
            "type": license_type,
            "duration": duration,
            "status": "unused",
            "activation_date": None,
            "expiry_date": None,
            "user_id": None
        }
        
        await bot.save_data()
        
        # Create success embed
        embed = discord.Embed(
            title="🔑 License Generated Successfully",
            description=f"**Type:** {license_type}\n**Duration:** {duration}\n**Status:** Unused",
            color=0x57F287
        )
        embed.add_field(name="License Key", value=f"```{license_key}```", inline=False)
        embed.set_footer(text=f"{CONFIG['bot_name']} • Generated")
        embed.timestamp = datetime.now()
        
        await safe_response(interaction, embed=embed, ephemeral=True)
        logger.info(f"License generated: {license_key} ({license_type}, {duration}) by {interaction.user}")

# Custom Duration Modal
class CustomDurationModal(discord.ui.Modal):
    def __init__(self, license_type: str):
        super().__init__(title="Custom Duration")
        self.license_type = license_type
        
        self.duration_input = discord.ui.TextInput(
            label="Duration in seconds",
            placeholder="Enter duration in seconds (e.g., 86400 for 1 day)",
            required=True,
            max_length=10
        )
        self.add_item(self.duration_input)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            seconds = int(self.duration_input.value)
            if seconds <= 0:
                raise ValueError("Duration must be positive")
                
            duration_str = f"{seconds}s"
            
            # Generate license
            license_key = str(uuid.uuid4())
            
            bot.license_data["licenses"][license_key] = {
                "type": self.license_type,
                "duration": duration_str,
                "status": "unused",
                "activation_date": None,
                "expiry_date": None,
                "user_id": None
            }
            
            await bot.save_data()
            
            # Create success embed
            embed = discord.Embed(
                title="🔑 License Generated Successfully",
                description=f"**Type:** {self.license_type}\n**Duration:** {duration_str}\n**Status:** Unused",
                color=0x57F287
            )
            embed.add_field(name="License Key", value=f"```{license_key}```", inline=False)
            embed.set_footer(text=f"{CONFIG['bot_name']} • Generated")
            embed.timestamp = datetime.now()
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            logger.info(f"Custom license generated: {license_key} ({self.license_type}, {duration_str}) by {interaction.user}")
            
        except ValueError:
            await interaction.response.send_message("❌ Please enter a valid number of seconds.", ephemeral=True)

# License Type Selection View
class LicenseTypeSelectView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=300)
        self.add_item(LicenseTypeSelect())

# Duration Selection View
class DurationSelectView(discord.ui.View):
    def __init__(self, license_type: str):
        super().__init__(timeout=300)
        self.add_item(DurationSelect(license_type))

# Generator Button View
class GeneratorView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🛠️ Generate License", style=discord.ButtonStyle.primary, custom_id="generate_license")
    async def generate_license(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not bot.is_admin(interaction.user):
            await interaction.response.send_message("❌ You don't have permission to use this.", ephemeral=True)
            return
            
        if not bot.license_data["license_types"]:
            await interaction.response.send_message("❌ No license types configured. Use `/add_license_type` first.", ephemeral=True)
            return
            
        view = LicenseTypeSelectView()
        await interaction.response.send_message("🔧 Select license type:", view=view, ephemeral=True)

# License Activation Modal
class LicenseActivationModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="License Activation")
        
        self.license_key = discord.ui.TextInput(
            label="License Key",
            placeholder="Enter your license key here...",
            required=True,
            max_length=100
        )
        self.add_item(self.license_key)

    async def on_submit(self, interaction: discord.Interaction):
        key = self.license_key.value.strip()
        
        if key not in bot.license_data["licenses"]:
            embed = discord.Embed(
                title="❌ Invalid License Key",
                description="The license key you entered is not valid.",
                color=0xED4245
            )
            await modal_response(interaction, embed=embed, ephemeral=True)
            return
        
        license_info = bot.license_data["licenses"][key]
        
        # Check license status
        if license_info["status"] == "active":
            embed = discord.Embed(
                title="❌ License Already Active",
                description="This license has already been activated.",
                color=0xED4245
            )
            await modal_response(interaction, embed=embed, ephemeral=True)
            return
        
        if license_info["status"] in ["expired", "revoked"]:
            embed = discord.Embed(
                title="❌ License Invalid",
                description=f"This license is {license_info['status']}.",
                color=0xED4245
            )
            await modal_response(interaction, embed=embed, ephemeral=True)
            return
        
        # Check if license type exists
        license_type = license_info["type"]
        if license_type not in bot.license_data["license_types"]:
            embed = discord.Embed(
                title="❌ License Type Not Found",
                description="The license type for this key no longer exists.",
                color=0xED4245
            )
            await modal_response(interaction, embed=embed, ephemeral=True)
            return
        
        # Activate license
        role_name = bot.license_data["license_types"][license_type]
        role = discord.utils.get(interaction.guild.roles, name=role_name)
        
        if not role:
            embed = discord.Embed(
                title="❌ Role Not Found",
                description="The role associated with this license type was not found.",
                color=0xED4245
            )
            await modal_response(interaction, embed=embed, ephemeral=True)
            return
        
        # Add role to user
        if not isinstance(interaction.user, discord.Member):
            embed = discord.Embed(
                title="❌ Error",
                description="This command can only be used in a server.",
                color=0xED4245
            )
            await modal_response(interaction, embed=embed, ephemeral=True)
            return
            
        try:
            await interaction.user.add_roles(role)
        except discord.Forbidden:
            embed = discord.Embed(
                title="❌ Permission Error",
                description="I don't have permission to assign this role.",
                color=0xED4245
            )
            await modal_response(interaction, embed=embed, ephemeral=True)
            return
        
        # Update license data
        activation_time = datetime.now()
        
        if license_info["duration"] == "lifetime":
            expiry_date = "lifetime"
        else:
            # Parse duration
            duration_str = license_info["duration"]
            if duration_str.endswith('s'):
                seconds = int(duration_str[:-1])
            else:
                seconds = bot.parse_duration(duration_str)
            
            expiry_date = activation_time + timedelta(seconds=seconds)
        
        bot.license_data["licenses"][key].update({
            "status": "active",
            "activation_date": activation_time.isoformat(),
            "expiry_date": expiry_date.isoformat() if expiry_date != "lifetime" else "lifetime",
            "user_id": str(interaction.user.id)
        })
        
        await bot.save_data()
        
        # Success embed
        embed = discord.Embed(
            title="✅ License Activated Successfully",
            description=f"You have been granted the **{role.name}** role!",
            color=0x57F287
        )
        embed.add_field(name="License Type", value=license_type, inline=True)
        embed.add_field(name="Duration", value=license_info["duration"], inline=True)
        if expiry_date != "lifetime":
            embed.add_field(name="Expires", value=f"<t:{int(expiry_date.timestamp())}:R>", inline=True)
        else:
            embed.add_field(name="Expires", value="Never", inline=True)
        
        embed.set_footer(text=f"{CONFIG['bot_name']} • Activated")
        embed.timestamp = datetime.now()
        
        # Send response with error handling
        await modal_response(interaction, embed=embed, ephemeral=True)
            
        logger.info(f"License activated: {key} for user {interaction.user} ({license_type})")

# Activator Button View
class ActivatorView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🔑 Activate License", style=discord.ButtonStyle.success, custom_id="activate_license")
    async def activate_license(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = LicenseActivationModal()
        await interaction.response.send_modal(modal)

# Admin Commands
@bot.tree.command(name="send_generator", description="Send license generator embed to a channel")
@app_commands.describe(channel_id="The channel ID where to send the generator")
async def send_generator(interaction: discord.Interaction, channel_id: str):
    if not bot.is_admin(interaction.user):
        await interaction.response.send_message("❌ You don't have permission to use this command.", ephemeral=True)
        return
    
    try:
        channel = bot.get_channel(int(channel_id))
        if not channel:
            await interaction.response.send_message("❌ Channel not found.", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="🛠️ License Generator",
            description="Click the button below to generate a new license.",
            color=0x5865F2
        )
        embed.set_footer(text=f"{CONFIG['bot_name']}")
        embed.timestamp = datetime.now()
        
        view = GeneratorView()
        await channel.send(embed=embed, view=view)
        await interaction.response.send_message(f"✅ Generator sent to {channel.mention}", ephemeral=True)
        logger.info(f"Generator embed sent to {channel.name} by {interaction.user}")
        
    except ValueError:
        await interaction.response.send_message("❌ Invalid channel ID.", ephemeral=True)
    except Exception as e:
        await interaction.response.send_message(f"❌ Error: {str(e)}", ephemeral=True)

@bot.tree.command(name="send_activator", description="Send license activator embed to a channel")
@app_commands.describe(channel_id="The channel ID where to send the activator")
async def send_activator(interaction: discord.Interaction, channel_id: str):
    if not bot.is_admin(interaction.user):
        await interaction.response.send_message("❌ You don't have permission to use this command.", ephemeral=True)
        return
    
    try:
        channel = bot.get_channel(int(channel_id))
        if not channel:
            await interaction.response.send_message("❌ Channel not found.", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="🔑 License Activator",
            description="Enter your license key below to activate your role.",
            color=0x57F287
        )
        embed.set_footer(text=f"{CONFIG['bot_name']}")
        embed.timestamp = datetime.now()
        
        view = ActivatorView()
        await channel.send(embed=embed, view=view)
        await interaction.response.send_message(f"✅ Activator sent to {channel.mention}", ephemeral=True)
        logger.info(f"Activator embed sent to {channel.name} by {interaction.user}")
        
    except ValueError:
        await interaction.response.send_message("❌ Invalid channel ID.", ephemeral=True)
    except Exception as e:
        await interaction.response.send_message(f"❌ Error: {str(e)}", ephemeral=True)

@bot.tree.command(name="add_license_type", description="Add a new license type")
@app_commands.describe(name="Name of the license type", role_name="Name of the role to assign")
async def add_license_type(interaction: discord.Interaction, name: str, role_name: str):
    if not bot.is_admin(interaction.user):
        await interaction.response.send_message("❌ You don't have permission to use this command.", ephemeral=True)
        return
    
    # Find role by name
    role = discord.utils.get(interaction.guild.roles, name=role_name)
    
    if not role:
        await interaction.response.send_message(f"❌ Role '{role_name}' not found.", ephemeral=True)
        return
    
    bot.license_data["license_types"][name] = role_name
    await bot.save_data()
    
    embed = discord.Embed(
        title="✅ License Type Added",
        description=f"License type **{name}** has been linked to role {role.mention}",
        color=0x57F287
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)
    logger.info(f"License type added: {name} -> {role.name} by {interaction.user}")

@bot.tree.command(name="remove_license_type", description="Remove a license type")
@app_commands.describe(name="Name of the license type to remove")
async def remove_license_type(interaction: discord.Interaction, name: str):
    if not bot.is_admin(interaction.user):
        await interaction.response.send_message("❌ You don't have permission to use this command.", ephemeral=True)
        return
    
    if name not in bot.license_data["license_types"]:
        await interaction.response.send_message("❌ License type not found.", ephemeral=True)
        return
    
    del bot.license_data["license_types"][name]
    await bot.save_data()
    
    embed = discord.Embed(
        title="✅ License Type Removed",
        description=f"License type **{name}** has been removed.",
        color=0x57F287
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)
    logger.info(f"License type removed: {name} by {interaction.user}")

@bot.tree.command(name="list_license_types", description="List all license types")
async def list_license_types(interaction: discord.Interaction):
    if not bot.is_admin(interaction.user):
        await interaction.response.send_message("❌ You don't have permission to use this command.", ephemeral=True)
        return
    
    if not bot.license_data["license_types"]:
        embed = discord.Embed(
            title="📋 License Types",
            description="No license types configured.",
            color=0x5865F2
        )
    else:
        embed = discord.Embed(
            title="📋 License Types",
            color=0x5865F2
        )
        
        for name, role_name in bot.license_data["license_types"].items():
            role = discord.utils.get(interaction.guild.roles, name=role_name)
            role_display = role.mention if role else f"Role '{role_name}' not found"
            embed.add_field(name=name, value=role_display, inline=False)
    
    embed.set_footer(text=f"{CONFIG['bot_name']}", icon_url=bot.user.avatar.url)
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="revoke_license", description="Revoke a license")
@app_commands.describe(key="The license key to revoke")
async def revoke_license(interaction: discord.Interaction, key: str):
    if not bot.is_admin(interaction.user):
        await interaction.response.send_message("❌ You don't have permission to use this command.", ephemeral=True)
        return
    
    if key not in bot.license_data["licenses"]:
        await interaction.response.send_message("❌ License key not found.", ephemeral=True)
        return
    
    license_info = bot.license_data["licenses"][key]
    
    # Remove role from user if active
    if license_info["status"] == "active" and license_info.get("user_id"):
        user_id = int(license_info["user_id"])
        license_type = license_info["type"]
        
        if license_type in bot.license_data["license_types"]:
            role_name = bot.license_data["license_types"][license_type]
            role = discord.utils.get(interaction.guild.roles, name=role_name)
            user = interaction.guild.get_member(user_id)
            
            if user and role and role in user.roles:
                await user.remove_roles(role)
    
    # Update license status
    bot.license_data["licenses"][key]["status"] = "revoked"
    await bot.save_data()
    
    embed = discord.Embed(
        title="✅ License Revoked",
        description=f"License `{key}` has been revoked.",
        color=0x57F287
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)
    logger.info(f"License revoked: {key} by {interaction.user}")

@bot.tree.command(name="grant_license", description="Manually grant a license to a user")
@app_commands.describe(user="The user to grant the license to", key="The license key to grant")
async def grant_license(interaction: discord.Interaction, user: discord.Member, key: str):
    if not bot.is_admin(interaction.user):
        await interaction.response.send_message("❌ You don't have permission to use this command.", ephemeral=True)
        return
    
    if key not in bot.license_data["licenses"]:
        await interaction.response.send_message("❌ License key not found.", ephemeral=True)
        return
    
    license_info = bot.license_data["licenses"][key]
    
    if license_info["status"] != "unused":
        await interaction.response.send_message("❌ License is not unused.", ephemeral=True)
        return
    
    license_type = license_info["type"]
    if license_type not in bot.license_data["license_types"]:
        await interaction.response.send_message("❌ License type no longer exists.", ephemeral=True)
        return
    
    role_name = bot.license_data["license_types"][license_type]
    role = discord.utils.get(interaction.guild.roles, name=role_name)
    
    if not role:
        await interaction.response.send_message("❌ Role not found.", ephemeral=True)
        return
    
    # Add role to user
    try:
        await user.add_roles(role)
    except discord.Forbidden:
        await interaction.response.send_message("❌ I don't have permission to assign this role.", ephemeral=True)
        return
    
    # Update license data
    activation_time = datetime.now()
    
    if license_info["duration"] == "lifetime":
        expiry_date = "lifetime"
    else:
        duration_str = license_info["duration"]
        if duration_str.endswith('s'):
            seconds = int(duration_str[:-1])
        else:
            seconds = bot.parse_duration(duration_str)
        
        expiry_date = activation_time + timedelta(seconds=seconds)
    
    bot.license_data["licenses"][key].update({
        "status": "active",
        "activation_date": activation_time.isoformat(),
        "expiry_date": expiry_date.isoformat() if expiry_date != "lifetime" else "lifetime",
        "user_id": str(user.id)
    })
    
    await bot.save_data()
    
    embed = discord.Embed(
        title="✅ License Granted",
        description=f"License `{key}` has been granted to {user.mention}",
        color=0x57F287
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)
    logger.info(f"License granted: {key} to {user} by {interaction.user}")

# Run the bot
if __name__ == "__main__":
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        logger.error("DISCORD_TOKEN environment variable not set!")
        exit(1)
    
    bot.run(token)