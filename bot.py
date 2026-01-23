"""
Telegram bot for managing Cloudflare Under Attack mode
"""
import json
import logging
from typing import Dict, List
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters
)
from cloudflare_api import CloudflareAPI, load_domains_config

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


class TelegramBot:
    """Main Telegram bot class"""
    
    def __init__(self, token: str, config_path: str = "config.json"):
        """
        Initialize the bot
        
        Args:
            token: Telegram bot token
            config_path: Path to config.json file
        """
        self.token = token
        self.config = load_domains_config(config_path)
        self.domains = self.config.get("domains", [])
        
        # Create application
        self.application = Application.builder().token(token).build()
        
        # Register handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("menu", self.show_domains_menu))
        self.application.add_handler(CommandHandler("status", self.check_all_status))
        self.application.add_handler(CallbackQueryHandler(self.handle_callback))
    
    def create_domains_keyboard(self) -> InlineKeyboardMarkup:
        """Create inline keyboard with domain selection buttons"""
        keyboard = []
        
        for domain in self.domains:
            domain_name = domain.get("name", "Unknown")
            button = [InlineKeyboardButton(domain_name, callback_data=f"domain_{domain_name}")]
            keyboard.append(button)
        
        # Add status check button
        keyboard.append([InlineKeyboardButton("🔍 Durum Kontrol", callback_data="status_check")])
        
        return InlineKeyboardMarkup(keyboard)
    
    def create_domain_actions_keyboard(self, domain_name: str) -> InlineKeyboardMarkup:
        """Create inline keyboard for domain actions (On/Off)"""
        keyboard = [
            [
                InlineKeyboardButton("✅ Under Attack Mode ON", callback_data=f"enable_{domain_name}"),
                InlineKeyboardButton("❌ Under Attack Mode OFF", callback_data=f"disable_{domain_name}")
            ],
            [InlineKeyboardButton("🔙 Geri", callback_data="back_to_domains")]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        welcome_message = (
            "👋 Cloudflare Under Attack Mode Yönetim Botu\n\n"
            "Bu bot ile Cloudflare alan adlarınızın Under Attack modunu yönetebilirsiniz.\n\n"
            "Komutlar:\n"
            "/menu - Domain listesini göster\n"
            "/status - Tüm domainlerin durumunu kontrol et\n\n"
            "Başlamak için /menu komutunu kullanın."
        )
        await update.message.reply_text(welcome_message)
    
    async def show_domains_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show domains selection menu"""
        if not self.domains:
            await update.message.reply_text("❌ Yapılandırma dosyasında domain bulunamadı.")
            return
        
        message = "📋 Lütfen yönetmek istediğiniz domain'i seçin:"
        keyboard = self.create_domains_keyboard()
        await update.message.reply_text(message, reply_markup=keyboard)
    
    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard callbacks"""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        
        if data == "back_to_domains":
            await self.show_domains_menu_callback(query)
        elif data == "status_check":
            await self.check_all_status_callback(query)
        elif data.startswith("domain_"):
            domain_name = data.replace("domain_", "")
            await self.show_domain_actions(query, domain_name)
        elif data.startswith("enable_"):
            domain_name = data.replace("enable_", "")
            await self.toggle_under_attack_mode(query, domain_name, enable=True)
        elif data.startswith("disable_"):
            domain_name = data.replace("disable_", "")
            await self.toggle_under_attack_mode(query, domain_name, enable=False)
    
    async def show_domains_menu_callback(self, query):
        """Show domains menu from callback"""
        if not self.domains:
            await query.edit_message_text("❌ Yapılandırma dosyasında domain bulunamadı.")
            return
        
        message = "📋 Lütfen yönetmek istediğiniz domain'i seçin:"
        keyboard = self.create_domains_keyboard()
        await query.edit_message_text(message, reply_markup=keyboard)
    
    async def show_domain_actions(self, query, domain_name: str):
        """Show action buttons for selected domain"""
        domain_config = next((d for d in self.domains if d.get("name") == domain_name), None)
        
        if not domain_config:
            await query.edit_message_text(f"❌ Domain bulunamadı: {domain_name}")
            return
        
        # Get current status
        # Support both 'api_key' and 'global_api_key' for backward compatibility
        global_api_key = domain_config.get("global_api_key") or domain_config.get("api_key")
        cf_api = CloudflareAPI(
            zone_id=domain_config["zone_id"],
            global_api_key=global_api_key,
            email=domain_config["email"]
        )
        
        is_under_attack, error = cf_api.get_security_level()
        
        if error:
            status_text = f"⚠️ Durum kontrol edilemedi: {error}"
        else:
            status_text = "✅ AÇIK" if is_under_attack else "❌ KAPALI"
        
        message = (
            f"🌐 Domain: {domain_name}\n"
            f"📊 Mevcut Durum: {status_text}\n\n"
            f"Lütfen bir işlem seçin:"
        )
        
        keyboard = self.create_domain_actions_keyboard(domain_name)
        await query.edit_message_text(message, reply_markup=keyboard)
    
    async def toggle_under_attack_mode(self, query, domain_name: str, enable: bool):
        """Enable or disable Under Attack mode for a domain"""
        domain_config = next((d for d in self.domains if d.get("name") == domain_name), None)
        
        if not domain_config:
            await query.edit_message_text(f"❌ Domain bulunamadı: {domain_name}")
            return
        
        # Show processing message
        action_text = "açılıyor" if enable else "kapatılıyor"
        await query.edit_message_text(f"⏳ {domain_name} için Under Attack modu {action_text}...")
        
        # Perform API call
        # Support both 'api_key' and 'global_api_key' for backward compatibility
        global_api_key = domain_config.get("global_api_key") or domain_config.get("api_key")
        cf_api = CloudflareAPI(
            zone_id=domain_config["zone_id"],
            global_api_key=global_api_key,
            email=domain_config["email"]
        )
        
        success, error = cf_api.set_under_attack_mode(enable)
        
        if success:
            status_text = "✅ AÇIK" if enable else "❌ KAPALI"
            message = (
                f"✅ İşlem başarılı!\n\n"
                f"🌐 Domain: {domain_name}\n"
                f"📊 Yeni Durum: {status_text}"
            )
        else:
            message = (
                f"❌ İşlem başarısız!\n\n"
                f"🌐 Domain: {domain_name}\n"
                f"⚠️ Hata: {error}"
            )
        
        keyboard = self.create_domain_actions_keyboard(domain_name)
        await query.edit_message_text(message, reply_markup=keyboard)
    
    async def check_all_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Check status of all domains via command"""
        await update.message.reply_text("⏳ Tüm domainlerin durumu kontrol ediliyor...")
        await self._check_all_status(update.message)
    
    async def check_all_status_callback(self, query):
        """Check status of all domains via callback"""
        await query.edit_message_text("⏳ Tüm domainlerin durumu kontrol ediliyor...")
        await self._check_all_status(query.message, edit=True)
    
    async def _check_all_status(self, message, edit: bool = False):
        """Internal method to check all domain statuses"""
        if not self.domains:
            text = "❌ Yapılandırma dosyasında domain bulunamadı."
            if edit:
                await message.edit_text(text)
            else:
                await message.reply_text(text)
            return
        
        status_messages = []
        
        for domain in self.domains:
            domain_name = domain.get("name", "Unknown")
            # Support both 'api_key' and 'global_api_key' for backward compatibility
            global_api_key = domain.get("global_api_key") or domain.get("api_key")
            cf_api = CloudflareAPI(
                zone_id=domain["zone_id"],
                global_api_key=global_api_key,
                email=domain["email"]
            )
            
            is_under_attack, error = cf_api.get_security_level()
            
            if error:
                status_icon = "⚠️"
                status_text = f"Hata: {error}"
            else:
                status_icon = "✅" if is_under_attack else "❌"
                status_text = "AÇIK" if is_under_attack else "KAPALI"
            
            status_messages.append(f"{status_icon} {domain_name}: {status_text}")
        
        result_message = "📊 Domain Under Attack Durumları:\n\n" + "\n".join(status_messages)
        result_message += "\n\n🔙 Ana menüye dönmek için /menu komutunu kullanın."
        
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 Ana Menü", callback_data="back_to_domains")]
        ])
        
        if edit:
            await message.edit_text(result_message, reply_markup=keyboard)
        else:
            await message.reply_text(result_message, reply_markup=keyboard)
    
    def run(self):
        """Start the bot"""
        logger.info("Bot starting...")
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)


def main():
    """Main entry point"""
    import os
    from dotenv import load_dotenv
    
    # Load environment variables
    load_dotenv()
    
    # Get bot token from environment
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    
    if not token:
        logger.error("Telegram bot token not found! Please set TELEGRAM_BOT_TOKEN environment variable or add it to config.json")
        return
    
    # Create and run bot
    bot = TelegramBot(token)
    bot.run()


if __name__ == "__main__":
    main()
