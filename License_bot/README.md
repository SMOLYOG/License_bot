# 🔐 License Bot

> **Professional Discord License Management System** 

[![Discord.py](https://img.shields.io/badge/discord.py-2.6.3-blue.svg)](https://github.com/Rapptz/discord.py)
[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

## 📋 Description

License Bot is an advanced Discord bot built with **discord.py 2.x** that implements a professional license management system. The bot allows administrators to generate and manage license keys with different types and durations, while providing users with an intuitive license activation interface through modern Discord interactions.

## ✨ Features

### 🛠️ **For Administrators**
- **🔑 License Generation** - Create UUID-based license keys
- **⏰ Flexible Durations** - 3 days, 7 days, 30 days, lifetime, or custom
- **🏷️ License Types** - Configure different license types linked to Discord roles
- **📊 Management** - Full overview, activation, deactivation, and revocation of licenses
- **👥 Manual Granting** - Direct license assignment to users

### 👤 **For Users**
- **🎯 Easy Activation** - Simple interface for entering license keys
- **🏆 Automatic Roles** - Instant Discord role assignment after activation
- **⚡ Instant Effects** - Licenses only activate when used by the user

### 🤖 **Automatic Features**
- **⏰ Expiration Monitoring** - Automatic checking every minute
- **🔄 Role Removal** - Automatic role removal after license expiration
- **💾 Persistent Storage** - Secure data storage in JSON format
- **🛡️ Error Handling** - Comprehensive error handling and fallback mechanisms

## 🎮 User Interface

### 🖱️ **Modern Interactions**
- **📱 Slash Commands** - All commands as slash commands
- **🔘 Buttons & Menus** - Intuitive selection menus and action buttons
- **📝 Modal Forms** - Elegant forms for data input
- **🎨 Rich Embeds** - Colorful embeds with consistent design

## 📦 Installation

### 🔧 **Requirements**
- Python 3.11+
- Discord Bot with appropriate permissions
- Discord Server with roles to manage

### 🚀 **Quick Start**

1. **📥 Clone repository**
   ```bash
   git clone https://github.com/your-repo/discord-license-bot.git
   cd discord-license-bot
   ```

2. **📦 Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
   Or using pip directly:
   ```bash
   pip install discord.py aiofiles python-dotenv
   ```

3. **⚙️ Configuration**
   
   **🔑 Setup environment file:**
   ```bash
   cp .env.example .env
   ```
   
   **📝 Edit .env file and add your Discord bot token:**
   ```bash
   # Open .env in your text editor and replace:
   DISCORD_TOKEN=your_discord_bot_token_here
   # with your actual bot token
   ```

   **🎛️ Optional: Configure bot settings in .env:**
   ```bash
   GUILD_ID=your_server_id_here
   ADMIN_ROLE_NAME=your_admin_role_name_here
   BOT_NAME=License Bot
   ```

4. **🏃‍♂️ Run**
   ```bash
   python bot.py
   ```
   
   **Or use the helper script for guided setup:**
   ```bash
   python start.py
   ```

## 🎯 Commands

### 👨‍💼 **Administrative Commands**

| Command | Description | Usage |
|---------|-------------|-------|
| `/add_license_type` | 🏷️ Add new license type | `/add_license_type name:Premium role:@Premium` |
| `/remove_license_type` | 🗑️ Remove license type | `/remove_license_type name:Premium` |
| `/list_license_types` | 📋 List all types | `/list_license_types` |
| `/send_generator` | 🛠️ Send license generator | `/send_generator channel_id:123456789` |
| `/send_activator` | 🔑 Send license activator | `/send_activator channel_id:123456789` |
| `/revoke_license` | ❌ Revoke license | `/revoke_license key:uuid-key` |
| `/grant_license` | 🎁 Manually grant license | `/grant_license user:@User key:uuid-key` |

### 🔧 **Interactive Interfaces**

**🛠️ License Generator:**
- "Generate License" button for administrators
- License type selection menu
- Duration selection menu
- Modal form for custom duration

**🔑 License Activator:**
- "Activate License" button for users
- Modal form for key input
- Automatic verification and activation

## 🎨 Usage Examples

### 📝 **1. Creating License Type**
```
/add_license_type name:Premium role:@Premium Role
```

### 🔑 **2. License Generation**
1. Use `/send_generator` in admin channel
2. Click "🛠️ Generate License" button
3. Select license type
4. Select duration
5. Receive UUID key

### ⚡ **3. License Activation**
1. User clicks "🔑 Activate License"
2. Enters received UUID key
3. Automatically receives Discord role
4. License starts counting down

## 🏗️ Architecture

### 📊 **Data Structure**
```json
{
  "license_types": {
    "Premium": "Premium Role",
    "VIP": "VIP Role"
  },
  "licenses": {
    "uuid-key": {
      "type": "Premium",
      "duration": "30d",
      "status": "active",
      "activation_date": "2025-01-01T12:00:00",
      "expiry_date": "2025-01-31T12:00:00",
      "user_id": "123456789"
    }
  }
}
```

### 🔄 **License States**
- **🆕 `unused`** - License generated, not activated
- **✅ `active`** - License active, user has role
- **⏰ `expired`** - License expired, role removed
- **❌ `revoked`** - License revoked by admin

## 🛡️ Security

- **🔐 Secure Keys** - Cryptographically generated UUIDs
- **🛡️ Access Control** - Administrative commands protected by roles
- **👁️ Private Responses** - License keys sent as ephemeral messages
- **✅ Data Validation** - Comprehensive user input validation

## 🔧 Discord Permissions Configuration

### 🤖 **Bot Permissions**
- ✅ Manage Roles
- ✅ Send Messages
- ✅ Use Slash Commands
- ✅ View Channels
- ✅ Send Messages in Threads

### 👑 **Administrator Role**
Bot checks membership in role specified in `CONFIG["admin_role_name"]`

## 🐛 Troubleshooting

### ❓ **Common Issues**

**🔌 Bot won't connect:**
- Check Discord token
- Check bot permissions
- Check internet connection

**⚠️ Commands not working:**
- Check if bot has slash commands permissions
- Restart and check sync commands

**🚫 Cannot generate licenses:**
- Check if you have administrator role
- Check if bot has role management permissions

## 🤝 Contributing

Want to help with development? Awesome! 

1. 🍴 Fork the repository
2. 🌿 Create feature branch (`git checkout -b feature/AmazingFeature`)
3. 💾 Commit changes (`git commit -m 'Add some AmazingFeature'`)
4. 📤 Push to branch (`git push origin feature/AmazingFeature`)
5. 🔄 Open Pull Request

## 📜 License

Distributed under the MIT License. See `LICENSE` for more information.

## 📞 Contact

**Discord:** [Your Discord]  
**GitHub:** [Your GitHub]  
**Email:** [Your Email]

---

<div align="center">

**⭐ If you like this project, leave a star! ⭐**

Made with ❤️ and ☕

</div>